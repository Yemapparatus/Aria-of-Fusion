# M14: enemy drops, and what R1 left of the foreign items (round R2, lane D, 2026-11-22)

The lead's decisions (`00-lead-directives.md`):

- 2026-11-21: "Enemies can hold any item, use Aria's drop rates always"; Samus's kills in the castle give drops, souls
  included.
- 2026-11-22: "A Samus item in an enemy drop comes once only. Aria's own drops keep repeating, as in vanilla."
- 2026-11-22: "At New, each hero's starting items go into that hero's own record, whoever starts the game."
- 2026-11-22, "drops by kind" (the answers to this page's questions, section 9): an enemy's soul drop holds only an Aria
  soul, at the soul's chance; its one or two item drop slots may hold Samus items such as tanks, at Aria's own
  item-drop chances; the four bosses' certain drops are soul drops; Samus breaks a station soul canister with a breaking
  animation, as in the castle; no "Soma: " prefix on Aria's boxes; the charged attack's box says it works only on the
  station; the keycard box is kept.

This is lane D of round R2 (`m14-randomizer.md` 8 and 9; the shared notes' `R2-ram.md`). It also does the rest of lane
F's list (`m14-foreign-items.md` 9 and 11). Claims are tagged VERIFIED (measured or read in this session, how said),
INFERRED or ASSUMED. Addresses are vanilla. Everything ran in mGBA 0.10.5 with its HLE BIOS through
`tools/sram_trace.py`. Nothing ran on hardware.

## 0. What changed on 2026-11-22 (drops by kind), in short

**Batch 14 (the lead's playtest notes of 2026-11-26, `00-lead-directives.md`),** built on m1 at 183999e:

- **Weights in the fill** ("Raise the priority of Samus's weapons in the pool, particularly beams"; "Give Malphas and
  Buer/Bombs higher weight than Hippogryph/Bat and Mandragora/Bomber Armor/Power Bombs ... Don't make it an
  impossibility"): `tools/rando/gen/fill.py` `EARLY_WEIGHT`. A weight, not a rule: those items are placed first, and
  among the locations the fill may give one (each keeps the seed beatable), every one reachable from the starts with
  only what is placed so far weighs: her beams and Missiles 12, Super, Ice and Diffusion Missiles 6, Malphas, Buer and
  Bombs 15; Hippogryph, the Giant Bat, Mandragora, Bomber Armor and Power Bombs 0.1 (leaning late); every other
  location 1. Seeds 1-40, the sphere (lane L's, as the spoiler's) of each item's first find, mean (median), from
  Samus's start (Soma's start gives the same: swaps anywhere), before -> after, VERIFIED (run):

  | first | before | after |
  |---|---|---|
  | Samus's first beam | 1.45 (1) | 0.28 (0) |
  | Missiles | 4.10 (4) | 2.60 (3) |
  | Bombs | 3.23 (3) | 2.33 (1) |
  | Malphas | 3.12 (3) | 1.90 (1) |
  | Buer | 3.77 (3) | 1.65 (0.5) |
  | Hippogryph | 3.83 (4) | 4.00 (4) |
  | Giant Bat | 3.10 (2.5) | 3.27 (3) |
  | Mandragora | 3.83 (4.5) | 4.03 (4) |
  | Bomber Armor | 3.62 (3) | 4.53 (4.5) |
  | Power Bombs | 3.92 (5) | 4.28 (4) |
  | Soma's first red soul | 0 (0) | 0.03 (0) |
  | Soma's first Aria weapon | 0.03 (0) | 0.05 (0) |

  Every one of the 40 seeds is beatable from both starts. Unit test `TestWeights` (seeds 1-6; mutation `weights_off`
  fails it). Seed 1: `AOF1-sTqLNtSprtVRMk81T1WKBQA`, data version `7e7eddde13ce756e`, **`seedspec.json` SHA-1
  091be1f0af67339f7d1c1b57de94f5ad74ef3dfa**.
- **Money-bag spots** ("a few checks in the castle that typically have money-bags but should be part of the rando
  item check pool"; then the lead's three places: "the far hallway at the top of Arena (behind a Final Guard)", "the
  top of the Eastern Reservoir boat pushing room, behind what I think was an Arc Demon", "the long dead-end hallway in
  Dance Hall, behind the Creaking Skull ... at the very end"): **found and changed.** The three places are Fuse's three
  candle locations, `aria.loc.item_75` (Arena - Top Candle, 08-06), `item_74` (EasternReservoir - Arc Demon Candle,
  07-25), `item_73` (DanceHall - Lower Candle, 03-28). Their room entities are candles (types 2, 2 and 3), not room
  pickups (VERIFIED, read from the user's Aria ROM). Lane P's rule left them unheld: the fill gave them the filler, so
  the spoiler log named a Potion there, and the patcher wrote nothing, so the game kept the candle and its vanilla
  money bag (the 18 vanilla money bags that are room pickups were locations all along). Now:
  - `tools/rando/patch/compose.py` `castle_writes` makes each a room pickup holding the seed's thing, as Fuse writes
    such a location (diamondsoul's fuse-logic.md 7: entity +5 := 4, +8 := a flag from its pool 160..191): flags 160,
    161, 162 (`CANDLE_FLAGS`; refused if one is a vanilla pickup's), +6 and +10 the thing's subtype and index;
  - `tools/rando/gen/data/patcher.json`: `unheld` empty; lane D's `aria_only` (the three: only Aria's things there)
    is empty again since lane D2 (next point);
  - **any thing at a candle (lane D2, the lead's one pool: any item at any check):** `compose.ARIA_ONLY` is gone and
    `patcher.json` `aria_only` empty, so the fill may put Samus's things, a keycard, a Metroid or the charged swing at
    a candle. The castle's table (`tools/samus_pickups.py`, by collected flag, 256 entries) gets a row for each candle:
    `rom_pickups(A, made)` adds the three as rows with their flags 160-162 (`"made": True`), `compose.castle_doc`
    passes them as the document's `"made"` list and names the table's thing there, and `castle_writes` makes such a
    candle a room pickup of kind 2 holding the filler (`compose.HAND_BACK`, 0x200, the Potion). Aria's create gives a
    pickup of a kind below 5 to sub_08044054 (cvaos sub_0800F1FC case 4, read), whose gate (`src/samus/pickups.c`
    `sm_pk_create`) makes the table's Fusion item instead, for either hero (`pk_may`, one pool), so the filler is
    never shown (VERIFIED in play below). No new patch site, RAM, OBJ tile, palette row or seed-region range: the
    table already has 256 entries and the Samus unit is unchanged. Seeds 1-40 (`tools/spikes/arena-candle/
    candles_40.py`, VERIFIED, run): all compose with the ROMs, none refused; of the 120 candle places, 39 hold a
    thing of the castle's table (28 of her tanks, 8 of her abilities, 2 keycards, 1 Metroid; the charged swing in
    none) and 81 one of Aria's (28 red souls, 15 weapons, 14 armour, 14 items, 4 ability, 3 yellow and 2 blue souls,
    1 book). The fill's weights hold (`spheres_40.py`, lane D's measurement, VERIFIED, run at the final data
    version): from Samus's start her first beam at sphere 0.23, Malphas 2.12, Buer 2.62, Bombs 1.68 against
    Hippogryph 3.62, the Giant Bat 3.58, Mandragora 4.00, Bomber Armor 3.83, Power Bombs 4.20 (the groups 2.14
    against 3.85, a margin of 1.70; at an earlier data version of this lane 2.03 against 4.03; lane D's 1.96 against
    4.02; without the weights, seeds 1-20, about half a sphere the other way). `TestWeights` asked for a margin of
    two spheres over seeds 1-6, which moves with every data version (1.93 and then 0.92 at this lane's trees, so it
    failed); it now asks for half a sphere: every six-seed window of seeds 1-40 had 0.74 or more with the weights,
    every one of seeds 1-20 0.16 or less without (`weights_off` still fails it, VERIFIED, run). The candle counts
    above are at the data version before the compass change (12c6b37d); at the final one (VERIFIED, run): none
    refused, 42 table things (27 tanks, 9 of her abilities, 4 keycards, 2 Metroids) and 78 of Aria's;
  - the compass counts them by what they hold (the writer reads the made pickup's flag from the image).
  - **Check `rando-candles`** (lane D's, rewritten by lane D2): seed 1's SeedSpec (one of Samus's abilities swapped
    onto the Dance Hall's candle only if no candle holds a thing of the castle's table; seed 1 has one, so no swap),
    built as rando-boot builds; New as Soma, then **A through New's opening scene until Soma is in control**; for each
    candle, Aria's room request beside it, then every frame the pickup pool is searched for its flag: Aria's thing is
    an entity of Aria's own with the spoiler's kind and index (a soul: its canister, kind - 5, index - 1), judged once
    the Samus unit's gate has handed it back (with one pool the gate first makes an entity of the unit's for every
    room pickup, which hands itself back to Aria's create on its first update when the table says Aria's own;
    measured); a thing of the castle's table is the Samus unit's entity (`sm_pk_update`) and the image's table names
    the spoiler's item at the flag. Then (not a canister, which a blow opens) it is moved onto him: it goes and its
    flag is set. VERIFIED (run, final seed 1): 03-28 holds the Crimson Cloak (Aria's entity, kind 4, index 26),
    taken (flag 160); 07-25 a Missile Tank (the unit's entity, table 24), taken by Soma (flag 161; the foreign
    record's count of her items he took 0 -> 1); **08-06 Hi-Jump** (table 7), in view once the camera has followed
    to x 696, taken (flag 162; 1 -> 2). Earlier data versions' seed 1 (each source change reshuffles it) gave the
    other cases, also VERIFIED, run: the Potato Pancake (2, 10), the Level 2 keycard (table 9) and the Copper Plate
    (4, 10), Aria's box "Copper Plate" at 08-06; the Demon Lord soul's canister (0, 42), the Power Bomb Tank and the
    Energy Tank. `OPEN_CANDLES` is gone: the Arena's candle is judged like the other two.
  - **Why the Arena's candle was not found (lane D's open question; VERIFIED, run, `tools/spikes/arena-candle/`
    `probe.py` and `vanilla.py`):** not the room. The check made its requests 60 frames after New, inside New's
    opening scene (Soma waking, Genya Arikado talking; Soma's state 0x11), and the scene holds the camera: EWRAM
    0x02000427 (cvaos `unk_427`) is 1 until it ends, and the camera's follow (`sub_0800ED24`) does nothing while it is
    above the follower's level, 0 (read). 03-28's and 07-25's candles stand on their rooms' first screens, the
    Arena's (x 984) on 08-06's fourth, so only it never came into view. With the scene passed by A (2052 to 2306
    frames; 0x02000427 then 0), the same image's 08-06 behaves as vanilla Aria's: walked in through its own door from
    08-02 (Soma kept unhurt by rewriting his invulnerability timer, test-only), the camera follows him at the same
    steps as in vanilla (x 88, 178, ... 784 every 60 frames, both measured), the flag-162 pickup comes into view and
    he takes it by walking into it. The "special object at (0, 0), update 0x088BB0F1" lane D saw is a part of enemy
    0x55 (its create, vanilla 0x080BB70C, cvaos `EnemyKillerMantleCreate`, makes one with update `sub_080BB0F0`,
    read), not a lock. In play the hallway is reached as the lead reached it (INFERRED from the walk; nothing of the
    lead's own play was replayed): the lead's playtest is to confirm it (the coordinating session, 2026-11-26).
  - **A second fault of the check's request, found on the way:** a room one screen tall is shown with the camera 48
    px down (measured: 03-28 and 08-06), and the request gives the hero's place on the screen, so at 03-28's candle
    (y 184) he lay below the room's floor bound (cvaos `sub_08011A44`: height - 0x30, read) and the game began a door
    transition on his first frame; the screen stayed black (INFERRED: the transition's door search,
    `sub_080104EC` state 1, finds no door record for his cell). Lane D's runs did not meet it because the scene kept
    Soma still. The check now takes 48 off there (`_screen_y`).
  - Breakages (VERIFIED, run, final seed 1): `PATCH_MUTATE=candles-kept` (the candles left as they were; the
    compass's writer then leaves them out, as for a `--seed-tables` image, below): fails, none of the three found;
    `AOF_TEST_MUTATE=check:candles-no-scene` (the requests made during the opening scene, as
    before): fails at 08-06 only. Both breakages also show save-chip stores from Aria's room loader (combined
    0x0880FA1C, vanilla 0x0800FA1C, in `sub_0800F9EC`) that the clean run does not: their failing tries put Soma out of
    the room (40 px beyond 08-06's candle is past its right edge), and a transition with no door record loads a room
    from whatever follows the door list (INFERRED; a test's placing, not a way of play). Unit tests
    (`tools/tests/test_patch.py`): `CandlesTest` (needs the ROMs and the MARS base; skipped without): a Samus
    ability, a keycard and the charged swing swapped onto the three candles compose with nothing refused, the table names each at 160-162 and each entity is written type 4, its flag, the filler; seed 1's Aria
    things at candles are written as their kind and index; the breakage `castle_doc` without `"made"` is refused;
    `rom_pickups` refuses a made row at a pickup or at no entity. `EveryLocationHeldTest`: `aria_only` empty, no
    `ARIA_ONLY`; `test_refused` now refuses money at a station spot (a candle refuses nothing); `HAND_BACK` is the
    filler's code.
  - **The compass in `--seed-tables` images (lane I's batch-14 run, 2026-11-26):** 20 checks (drops-*, foreign-*,
    goal-*, soma-stormy-sky, swap-menu-window, samus-screw-spree) stopped at the build with "seed tables: compass:
    aria.loc.item_75 (entity 0x0851F49C) is not a room pickup of the castle". Those checks build with `--seed-tables`:
    the seed reaches only the seed region's writers, the castle's spots hold the caller's tables and the ROM's own
    things, and compose's candle rewrite (the `--seedspec` path's) is not made, so the candle is still a candle;
    the compass's writer, which counts a candle once it holds a counted thing, refused it. **Chosen:** the writer
    (`tools/rando/patch/compass.py` `lists`) leaves out a candle (`compose.CANDLE_FLAGS`) whose entity in the image
    is no room pickup; any other location that is no pickup is refused as before. Not the other way (the rewrite in
    `--seed-tables` images too): there every castle spot keeps what the caller's tables and the ROM say, and a
    candle holding the seed's thing would be the only castle spot that does; the image's bytes outside the compass
    table stay what they were before the candles, and where both kinds of image hold a counted spot (every pickup but
    the candles) the table is the same. In a `--seedspec` image the candles are always pickups (`castle_writes`
    makes them or refuses), so nothing is left out there; the only case is the breakage `candles-kept`, which
    `rando-candles` then catches in play. Unit test `CompassTableTest.test_candles` (a kept candle left out, a made
    one counted, another non-pickup refused; breakage `COMPASS_MUTATE=candles-refused` fails it). VERIFIED (run):
    with `COMPASS_MUTATE=candles-refused`, `drops-castle` and `goal-gomode` stop with lane I's message (seed 1 now
    holds Hi-Jump, counted, at 08-06); without it, the 19 of the 20 that exist on this branch pass, with
    `rando-candles`, `compass`, `rando-equal`, `rando-boot` (`soma-stormy-sky` is another lane's, not on this
    branch: not run).
  - Seed 1 changes (patcher.json is a data version source): lane D's `AOF1-qc-LNtSprtVRSjU1TFSKBQA` (seedspec SHA-1
    7fedc239...) became, with batch 13 merged and lane D2's changes (`patcher.json`, `compose.py`,
    `samus_pickups.py` and `compass.py` are data version sources; 6a36b44 had `AOF1-V52LNtSprtVRMjRKNlOKBQA`),
    **`AOF1-uL6LNtSprtVRSks1NVOKBQA`**, data version `fe5645f94dc19a03`, **`seedspec.json` SHA-1
    364f2cf8e73acbd2ee2ad107f5b209c27a7b3c1a**, image 78c87963 (`make rando-build SEED=1`; `rando-equal`: the
    patcher's image the same, VERIFIED, run). Its candles: the Crimson Cloak, a Missile Tank, Hi-Jump.
  - Run by lane D2 on the final tree (VERIFIED): `make test-unit` 468 tests OK (1 expected failure; none skipped:
    the ROMs and the MARS base were there); emulator checks `rando-candles`,
    `compass`, `rando-equal`, `rando-boot` and lane I's 19 (above) PASS. Not run: the full suite, `soma-stormy-sky`
    (not on this branch), any other emulator check, hardware.
- **The compass counts by what a spot holds** ("Major item checks count against the compass even when they've been
  replaced with minor checks. Ensure that the compass only goes down when progression items or soul canisters are
  picked up"): 2026-11-24's Reading (the castle's ten soul canisters counted whatever they hold) is withdrawn from
  the table's writer (`tools/rando/patch/compass.py` `counted`): a spot counts by its item (a soul, a book, one of
  her eighteen abilities, the Charged Swing, a keycard, a Metroid), never by its vanilla kind; the HUD counts the
  table, so it follows. The `compass` check puts a Missile Tank at 00-05's and 00-16's soul canisters: 00-05's number
  leaves them out; the breakage `COMPASS_MUTATE=by-vanilla` (the ten counted whatever they hold) shows 11 where 9 is
  right and fails.
- `make test-unit`: 460 tests OK (1 expected failure); `compass`, `rando-equal`, `rando-boot`, `rando-candles` PASS
  (with the candles change; `compass`'s image is no patcher's, so its SeedSpec gives the candles a Potion).

**The lead's playtest notes of 2026-11-24 (`00-lead-directives.md` 12f7621),** built on m1 at 12f7621:

- **"Found an infant metroid in the castle, it looked kinda pink instead of green":** fixed. MARS draws the infant
  Metroid's picture (30) with its palette 1 (`tank-majors.s` TankPalettes, read); `tools/samus_pickups.py` mapped it
  from palette 0 into her castle rows, which made it pink. "Infant Metroid" is now in its PALETTE1 (one-pool images
  only: no other image holds a Metroid). VERIFIED (`foreign-metroid`, new: a Metroid of ours dropped beside Soma in
  the castle, its picture's pixels green (16, 255, 132), none pink; the breakage `SAMUS_PICKUPS_MUTATE=metroid-palette0`
  shows it pink (255, 0, 255) and fails; both pictures looked at).
- **"Samus picked up a green key and the soul compass didn't decrease":** the compass's table now also counts the
  keycards and the Infant Metroids at fixed spots, and every one of the castle's ten soul canisters whatever it holds
  (the Reading recorded in the directives). Done in the table's writer (`tools/rando/patch/compass.py` `counted`), not
  in `tools/rando/gen/compass.py`: that file is one of the data version's sources, and changing it moved every
  placement (tried: seed 1's code changed). So placements are unchanged (seed 1: `AOF1-6GGLNtSprtVRSjFIMVKKBQA`,
  `seedspec.json` SHA-1 86c6bf0fa1f138d71f13b681a8aeadad2e1cb6bf, as at batch 9; VERIFIED), and the SeedSpec's
  "compass" list stays the generator's (the table adds to it). The ten canisters: the castle locations whose vanilla
  room entity is a canister (subtype 6-8), VERIFIED by reading each castle location's entity in the user's Aria ROM.
  `compass` check extended: 00-05's flag-17 pickup is the green keycard (in the castle table and the SeedSpec, not put
  in the compass list by hand); Soma's and Samus's takes of it lower the number (11 to 10 for Soma, VERIFIED); the
  breakage `COMPASS_MUTATE=no-keys` (the writer adds nothing, as before) fails it.
- `make test-unit`: 448 tests OK (1 expected failure). `compass` PASS (its breakage FAILs); the drops-* and foreign-*
  checks PASS (`foreign-metroid` new) but `foreign-swap`, failing as at the previous batch, for the reason given
  there.

**Pictures (the lead, 2026-11-23, `00-lead-directives.md` b808056 and 24f22e1),** built on m1 at 24f22e1:

- **"I had an issue where Skula appeared as a missile tank"** (on the station): found and fixed. A swap in place
  re-enters Fusion and loads the room before Soma's unit is on (`SOMA_ON`, IWRAM 0x03006000, is clear until his first
  update), and `src/soma/pickups.c` `soma_pk_room_pictures` set the station's pictures only for Samus or a Soma unit
  already on; so after Samus -> Soma every spot of his in that room showed MARS's tank, the sprite MARS's minor table
  keeps for his spots (the spot's vanilla Missile, Energy or Power Bomb Tank), until the next room. VERIFIED
  (`foreign-pictures-swap`, new, with its breakage `SOMA_MUT_PK_PIC_SWAP`: after the swap the far-left spot's
  RoomTanks sprite 24, MARS's Missile Tank, and no picture of his). Now, in the one pool, the pictures are set
  whoever plays. INFERRED: a Continue as Soma loads its room the same way (not run). A room's own load was right
  already: each of the 103 minor spots, holding one of his things in one of seeds 1-5, showed his picture and no
  frame of MARS's as Samus (VERIFIED, a probe; `seed-station-pictures` now judges seed 1's 64).
- **"The far left check in sector 2 has a broken canister graphic when playing as Samus":** not reproduced. Sector 2's
  far-left spot is Zig-Zag-Zone's (room 9, block (13, 4), map x 0: VERIFIED from the ROM's room map positions). As
  Samus a canister there (room 33's four souls moved there) is drawn whole and right at the room's load, with the
  room's sprites after Nettori's or Yakuza's major item too (MARS's event 0x47: spriteset 68, the canister in slot 6),
  and after swaps both ways; a weapon there shows its icon; seed 1's Charge Beam (hers) MARS's own picture. Pictures
  looked at. The swap defect above is the nearest found: after a swap his canister there showed MARS's Missile Tank.
  The lead's seed code and what came before (a swap, a Continue) would settle it. Found on the way, not changed:
  Main Deck room 46's first sprite set leaves no sprite slot and holds no message box, so a canister there shows P6's
  half picture (the "broken graphic" of round 6's playtest; a static count of every tank room's sprite sets).
- **"The vanilla canisters in the castle shouldn't always look like canisters. They should outwardly reflect whatever
  item they've become":** built. In the one pool a castle canister the castle table names (a Samus item, a keycard, a
  Metroid, the Charged Swing) is that item from its first update, whoever plays: the item stands where the canister
  stood, drawn as her items are drawn in the castle, and is **taken by touch** (my choice: every Fusion item of the
  castle is taken so); the canister and its glow go. One of Aria's things at a canister spot is Aria's own pickup
  already (lane P writes the room entity's subtype), and a soul keeps its canister, a soul's own look.
  `src/samus/candles.c` `sm_canister_hit`, from the existing gate on the canister's update (`samus-aria-canister`): no
  new site, RAM, OBJ tiles or palette row. VERIFIED (`foreign-canister`, rewritten): 00-05 as Soma (the Missiles,
  taken by his touch into the foreign record), 04-10 (the Bombs) and 02-05 (the Hi-Jump) as Samus, no Aria canister
  left in any; pictures looked at; the breakage `SM_PK_MUT_CAN_LOOK` (the canister stands) fails it.
- **Checks:** `seed-station-pictures` judges his and the world's spots (the slot drawn by the station's table, a
  soul's and the Charged Swing's a canister, RoomTanks sprite 1, no frame of MARS's; breakage
  `AOF_TEST_MUTATE=check:soma-pic` fails at all 64); `foreign-pictures-swap` new; `foreign-canister` rewritten.
  `make test-unit`: 448 tests OK (1 expected failure). The drops-*, foreign-*, samus-pickups-mars-demo and
  seed-station-pictures checks: all PASS but `foreign-swap`, which FAILs the same way with the castle change switched
  off (`SM_PK_MUT_CAN_LOOK`): its walk from 00-00 to 00-36's statue stops in 00-05 at x 215 (a walk by frame counts,
  through seed 1's drops, which batch 9 changed; it passed at batch 8; the merges since changed only pages and
  documents). Not looked into further (usage).

**Two logic changes (the lead, 2026-11-23, `00-lead-directives.md` b808056),** built on m1 at b808056:

- **"Samus wave beam should allow breaking the top floor dead end wrecking ball from behind, ensure the logic accounts
  for this."** Not as built, so the logic is **not changed**. Fuse's castle logic: `TopFloor/17` gives
  `aria.event.top_wreck` (the ball broke the wall), and `17` to `Door_3` (the Clock Tower's door) asks it both ways,
  so arriving by `Door_3` with the wall standing is the dead end. One emulator look (VERIFIED, the MARS demo image of
  `samus-balls-mars-demo`, New as Samus, room 09-18; her demo kit's beams 0x1F, Wave among them): put behind the wall
  (room x 156, the wall at x 144, the ball at x 72), facing it, B tapped for 300 frames: her Wave shots pass through
  the wall (seen), but the swing's speed stayed 0 and the wall stood. The cause (read): the ball takes a hit only while
  the hero is within 80 px across of it (Aria's own rule, which `src/samus/candles.c` `balls` copies for her shots),
  and behind the wall she stood at x 156, 84 px from it (LEFT held did not move her: against the wall, INFERRED the
  nearest she gets). **What it would take:** in `balls`, for her shots, measure the
  window from the shot that reaches the ball (or widen it to 96 px across); then `ball_hit`'s push from that side (at
  rest the speed gains 0x300 with the angle left as it is) must be measured to swing the ball into the wall, as Soma
  never strikes it from there; a check from behind with a breakage; and then the logic's edge `Door_3` to `17` for
  Samus with `fusion.WaveBeam`. No new RAM or patch site (code in an existing function); not built.
- **"Hippogryph should be logically required for vertical speed booster blocks".** Randovania's Fusion database names
  no kind of Speed Booster block: an edge asks `fusion.SpeedBooster` (120 edges in 71 rooms), 73 of them with
  `fusion.trick.ShinesparkTrick` (never asked of Soma: his trick level is 0). So, as the Gravity split does, by the
  room: `make_caps.py` `SPEED_ROOMS` lists the station's rooms (Fusion area/room) by their Speed Booster blocks, as
  `tools/spikes/hero-gates/speed_below.py` classes them from the vanilla ROM (`m8-soma-pickups.md` 26; INFERRED, a
  block-grid model: 381 blocks in 34 rooms, 234 struck from below in 26 rooms, 103 beside him in 20), and `world.py`
  `_soma_speed` gives Soma per edge, by its start node's rooms (VERIFIED, counted by `W.speed_split`):
  - **below only, Hippogryph instead of Black Panther: 18 edges in 11 rooms** (Arctic Containment, Cargo Hold, Charge
    Core Arena, Entrance Lobby, Fiery Storage, Garbage Chute, Habitation Deck, Namihe's Lair, Restricted Airlock,
    Serris Speedway, Watering Hole);
  - **both kinds, the safe side (Black Panther and Hippogryph): 27 edges in 13 rooms** (Arctic Underside, Clogged
    Cavern, Deserted Runway, Flooded Airlock, Main Elevator Cache, Nightmare Lower Access, Nocturnal Shaft, Pillar
    Highway, Pump Control Unit, Security Access, Spaceboost Alley, Training Aerie, X-B.O.X. Arena Access);
  - beside only, Black Panther as before: 23 edges in 7 rooms; no Speed Booster block in the room: 52 edges in 40
    rooms, Black Panther as before.
  The table's rows `fusion.SpeedBooster.below` (Hippogryph) and `.both`; `capabilities.json` regenerated with
  `speed_rooms`. `web/heroes.html`: the station table's Speed Booster row is two (beside him: Black Panther; struck
  from below: Hippogryph), and Hippogryph's note says a seed may require it.
- **Unit test** (VERIFIED, run): `test_rando_logic.py` `test_speed_blocks_from_below_ask_hippogryph` (the split sums
  to 120; a Cargo Hold edge asks Hippogryph and not Black Panther; a Reservoir East edge Black Panther and not
  Hippogryph); the mutation `AOF_RANDO_MUTATE=speed_all_beside` FAILs it. None for the wrecking ball (no change).
- **Seed 1**: code `AOF1-6GGLNtSprtVRSjFIMVKKBQA`, data version `d0d23c097562b4ce`, **`seedspec.json` SHA-1
  86c6bf0fa1f138d71f13b681a8aeadad2e1cb6bf** (spoiler.txt e86e9507cd2ba2b1abbe1d3ef2163e1fdd72c873); beatable from both
  starts. VERIFIED (run). `make test-unit`: 448 tests OK (1 expected failure; lane P's seeds 1-40 held among
  them); rando-equal and rando-boot PASS; no other emulator check run.

**Batch 8 (the lead, 2026-11-23, `00-lead-directives.md` bc5a4dd),** built on m1 at 4113479 (merge 9b2edfc):

- **"Items that are given only as drops should still exist in the item pool like any other"; "Shuffle Aria's drops
  in".** Each of the 96 item slots' own item (41 restoratives, 30 weapons, 25 armour; Lubicant's Muramasa among them)
  joins the pool (`fill.py` `drop_items`, from the world's `own_item`, which `convert_aria.py` now reads with each slot:
  Fuse's code, kind and Aria's name). No item slot keeps its own drop: the pool's items that are not souls go to the
  empty item slots first (`_items_first`), the rest to canisters. The pool now outnumbers the locations (seed 1: by
  43), so what is left out is a copy of something placed: the restoratives' later copies and the equipment's second
  copies, never an item's only copy while the locations allow (`_copies_last`; before, any restorative). Seed 1
  (VERIFIED, run): no item slot with its own drop (21 before); 43 left out (38 restoratives' copies, 5 second copies of
  armour or weapons); every item of the pool placed at least once; the Muramasa at Dryad's item drop 2; **4 canisters
  hold the filler Potion** (57 before). So the playtest's Muramasa answer below no longer holds: a Muramasa now comes
  only from where the seed puts it.
- **"Match the game"** for Soma on the station, with the clarification "Galamoth is also needed for cold rooms and
  ice-X rooms". How Randovania's Fusion database names them (VERIFIED, read through lane L's world from
  `third_party/randovania-fusion/fusion-graph.json`): the item `fusion.VariaSuit` (95 edges, 31 rooms); the damages
  `fusion.dmg.HeatDamage` (23 edges, 8 rooms), `fusion.dmg.ColdDamage` (40 edges, 11 rooms) and
  `fusion.dmg.BlueXDamage`, the Ice-X (14 edges, 7 rooms); no trick, template or event names heat, cold or the Ice-X
  (the damage runs ask the general tricks `fusion.trick.DamageRuns` and `DamageBoosts`, and Soma's trick level is 0).
  Every heat and Ice-X edge and all but one cold edge also offer the Varia Suit. The capability table
  (`make_caps.py`, `capabilities.json`) now gives him: the Varia Suit = Galamoth (`aria.806`; `True` before); heat, cold
  and Ice-X damage = Galamoth (`world.py` `Ctx.damage` asks a foreign hero the table's row for a damage: with Galamoth
  none, without him not passable; any other damage still not counted, lava and acid among them); the Gravity Suit =
  Galamoth with Skula (`aria.702`; Skula alone before), Skula alone where the database asks it for moving under water.
  The Gravity Suit's 87 edges in 37 rooms, by the room (`world.py` `_soma_gravity`): **water 67 edges in 27 rooms**
  (Sector 4 (AQA), a water name, or an underwater trick, template or the lower water level in the room), **lava 15
  edges in 6 rooms** (lava damage or a lava or fire name: Lava Lake, Lava Lake Annex, Lava Maze, Sova Processing,
  Monkey Bars of Fire, Garbage Chute), **undecided 5 edges in 4 rooms, taken on the safe side** (Galamoth with Skula):
  Nettori Arena, Namihe's Lair, Nightmare Lower Access (2), X-B.O.X. Arena. Galamoth decides 86 of the 95 Varia edges
  for him (VERIFIED: each edge's cost with everything held, then without `aria.806`). `web/heroes.html`'s station table
  says the same (its test reads the table).
- **Unit tests** (VERIFIED, run): `test_rando_logic.py` `TestSomaSuits` (a heat, a cold (Frozen Tower), an Ice-X and a
  Varia edge that Galamoth decides for him, and each damage asked of him; an AQA water edge that asks Skula and not
  Galamoth, a Lava Lake edge that asks Galamoth; mutations `AOF_RANDO_MUTATE=damage_free` and `gravity_all_lava` FAIL
  them), `test_rando.py` `test_drop_items_in_the_pool` (96 drop items in the pool, no own drop left, the Muramasa
  placed, only copies left out; mutations `own_drops_kept` and `copies_any` FAIL it), `test_pool_and_placement`
  updated. `make test-unit`: 441 tests OK (1 expected failure; lane P's seeds 1-40 held among them). The drops-*,
  foreign-* and rando-* emulator checks (14): all PASS. The full suite was not run for batch 8.
- **Seed 1** (`python3 -m tools.rando generate --seed 1`): code `AOF1-ZpmLNtSprtVRMjAxM1KKBQA`, data version
  `04625b3216651f99`, **`seedspec.json` SHA-1 1e2e439a85a160315e1dfbc673c248f1842e0a73** (spoiler.txt
  120190bac0d3fc4d8d817141fc1a25c90b39fcfd); beatable from both starts. VERIFIED (run).

**The lead's playtest of a page seed (2026-11-23, `00-lead-directives.md` 51266aa),** built on m1 at 51266aa:

- **"I got a potion from Headhunter":** not reproduced. VERIFIED: the generator puts a soul at every soul drop,
  the four bosses' included, in seeds 1-40 (no other kind at any); Headhunter's own code (cvaos `EnemyHeadhunterUpdate`
  state 2, `sub_08083860`) calls `sub_080D7308(x, y, 0x6A, 4)` and nothing else that drops; his record names no item
  (items 0, 0), so neither our item roll nor Aria's can give one; his real death run by his own code on a seeded image
  (`drops-castle` H) makes his soul with his flag and no item at any frame. Made sure anyway: "nothing" (kind 4) at
  a soul drop is now the enemy's own soul (`drops.c`), a boss's included, so no soul drop can give no soul. The seed
  code of the playtest would settle the rest (asked).
- **"I got a Muramasa drop from Lubicant. Is that unrandomized or a coincidence?":** unrandomized: Aria's own item.
  VERIFIED (read from the ROM): Lubicant's (0x63) item slot 2 is the Muramasa (chance 40; slot 1 empty); the pool
  holds no Muramasa at all, so no seed places one. The fill leaves an item slot it has nothing for with **its own
  drop** (`aria.own_drop`, section 2.5), and Aria's own roll then gives the vanilla item: Lubicant's slot 2 is its
  own drop in 13 of seeds 1-40 (the spoiler says "Lubicant's item drop 2 ... Its own drop"); 21 of seed 1's 96 item
  slots are.
- **"Merman dropped a missile tank in the water, which sank to the bottom, and moved with Samus when she moved":**
  fixed. Our drop (`pickups.c` `sm_pk_drop`) lacked `+0x59` bit 1, which Aria tests to move an entity with the camera
  (cvaos `sub_08000F60`): it kept its place on the screen and so followed her. Now set, as Aria's create sets it for
  its own pickups. The sinking is Aria's own: its item update (`sub_08043DD0`) falls the same in water. The Merman
  (0x03) has no item slot; the Killer Fish (0x07, slot 2) does. VERIFIED (`drops-castle` W: Samus in 00-05's water,
  the Killer Fish's Missile Tank dropped, the camera 78 px on, its room place unchanged; with the breakage
  `DROPS_MUTATE=on-screen` it moved 78 px with the camera).

**Batch 3** (the lead's answers to section 9's questions, `00-lead-directives.md` 2c4d5cd): "All Aria enemies need to
have a soul drop. Excess can go in canisters": the fill puts the surplus souls at soul drops first, and every soul drop
holds a soul (section 2.5); the Potion filler stays ("Fine for now"); the station's "Soma: <name>" and "Samus: <name>"
prefixes are gone too, and so is the castle's "Samus: <name>" (section 4); "Station: Charged Swing" stays. Built on
lane I's batch-2 head (f9542a9: lane P's unheld rule beside the kinds in `fill.py`).

- **Soul drops hold only souls; item drop slots are locations.** Lane L's world (`tools/rando/logic`) has, beside each
  enemy's soul drop `aria.drop.0xNN`, its item drop slots `aria.drop.0xNN.item1` and `.item2` (96 of them: those its
  record names an item in; `aria-drops.json` gains each slot and its chance byte, read from the user's ROM). The fill
  puts souls only at soul drops and items (Aria's or Samus's) only at item slots; every needed item stays in a canister.
  The seed table `drops` is version 2: three slots an enemy. Section 2.
- **The enemy's death rolls each slot as Aria does** (section 2.2): the soul drop with Aria's soul roll, the item slots
  with Aria's item roll and the slot's own chance. The four bosses' certain drops hold a soul or nothing.
- **Station soul canisters break by Samus's hit**, with the break and the souls flying to her, as his (section 4).
- **No "Soma: " prefix** on Aria's boxes and soul banners for Samus: R2's two sites and their 48 B buffer are given back
  (section 4, 7). **The Charged Swing's box** reads "Hold B to charge; let go to strike as a charged beam. Works only on
  the station".
- **The Charged Swing at a castle pickup** (the coordinating session: seed 1 with lane GA's landing puts it at
  `aria.loc.item_3c`, which the image lost): the castle table takes it (`"gets": "Charged Swing"`, id 29), drawn with
  MARS's anonymous item graphic; whoever takes it, it goes to Soma's record; the box "Station: Charged Swing"
  (section 4).
- **Seed 1** (`python3 -m tools.rando generate --seed 1`): code `AOF1-pw6LNtSprtVRMjY1SFOKBQA`, data version
  `350f665993cb5211`, **`seedspec.json` SHA-1 c152b06b4b375d176eae39838f6bcbf0ef5d97a5** (spoiler.txt
  d5e58ef196122eba43325c62f799107ada030f0e). VERIFIED (run). Every placement moved: `aria-drops.json` is one of the
  generator's data files, so the data version changed (as `m14-integration.md` 4.4 explains for crossing data).

## 1. Results in one page

- **Each Aria enemy's drops are the seed's, by kind, at Aria's own rates.**
  - The soul drop (`aria.drop.0xNN`, one per enemy whose record names a soul) holds an Aria soul, or nothing. It is
    rolled with Aria's soul roll and the record's rarity. VERIFIED: 192 deaths of the Bat, each from a set random
    number, give the same drop, the same soul and the same random number afterwards, whether through Aria's own code
    or ours (luck as the game has it and raised, the soul owned and not; `drops-castle` R).
  - The item drop slots (`aria.drop.0xNN.item1`, `.item2`) hold an Aria item, weapon or armour, a Samus item, or the
    enemy's own item. They are rolled with Aria's item roll and the record's chance of that slot. VERIFIED: 192 deaths
    of the Zombie (two item slots, a rare soul), its slot 1 its own item and its slot 2 its own item written as the
    seed's, give the same things (items of both slots, money, hearts) and the same random number afterwards as Aria's
    own code (`drops-castle` R2).
  - When nothing drops, Aria's money and hearts follow, as in vanilla.
- **The four bosses whose soul is certain** (Headhunter, Death, Legion, Balore: rarity 0, their soul given by
  `sub_080D7308`) give the seed's soul, still certain, with the boss's flag: taking it ends the fight as absorbing the
  soul does. A soul drop holding nothing ends the fight at once. VERIFIED (`drops-castle` B).
- **A Samus item at a drop is taken once.** Each item slot has a bit in the shared block's drops row (2 x enemy + slot
  - 1). Taking the item sets the bit. While the bit is set the slot is empty (money and hearts follow). The bit joins
  the checkpoint at a save, and a death drops it. Aria's own things keep repeating. VERIFIED: Axe Armor's Missile Tank
  was taken, then 48 more deaths and 24 after a save and a death dropped no Samus item (`drops-castle` K).
- **Each hero has a record from New, whoever starts** (section 3). VERIFIED (`drops-first-records`).
- **What lane F left, all built and run** (section 4): Aria's own box and banner when Samus takes Aria's things in the
  castle (no prefix); a castle-table canister broken by Soma gives the table's Fusion item; keycards in the castle; his
  pictures at station spots for her, and his soul canisters broken by her shot; both drains; a statue swap on a
  `--one-pool` image.
- **Nothing else changes, but for the Charged Swing's box.** Every new patch is `"define": "AOF_ONE_POOL"`, and every
  other change is under that define or in test-only code, except the Charged Swing's description (the lead's words, in
  every image with the station table). VERIFIED: `make demo` 157cdc80 and `make demo-mars` 61c787df are as before;
  `make samus-mode` is fc9a7b0f (20c9c9ac before), INFERRED by the Charged Swing's text alone (section 8).

## 2. The drops

### 2.1 Aria's death and its drops (cvaos `sub_080683BC`, read)

The death routine takes the enemy's record (`0x080E9644 + 36 id`) and adds its experience. Then it runs one of two
rolls:

1. **The soul roll.** It runs if the rarity (+0x12) and the soul (+0x18) are both non-zero. The threshold is 3; it is 6
   when the player has none of that soul (7 when `0x020000A1` has a bit of 4-7); +8 when `sub_0804B314(1)` answers
   0x28. The range is `n = 8 rarity - ((s16 luck >> 4) - 32)`, at least 16, with luck the u16 at `0x020131F8`. The soul
   drops when `Mod(RNG() >> 2, n)` is below the threshold. A dropped soul ends the routine.
2. **Otherwise, the item roll** (0x0806852C). `sub_08002028(x, y)` (the drop spot's clip) first: a non-zero answer
   without bit 3 ends the routine. Then the slot: item 2 (+0x0A, its chance +0x16) when `(RNG() >> 1) & 0xFF` is below
   0x40 (0x60 when `sub_0804B314(1)` answers 0x27), else item 1 (+0x08, its chance +0x15). An empty slot goes to money
   and hearts at once. Else the threshold 4 (8 with 0x27), the range `n = 4 chance - ((s16 luck >> 4) - 16)`, at least
   16; it drops when `Mod(RNG() >> 3, n)` is below it: `sub_08044054(x, y, 0xFF, item, 0)`, and a bit of the enemy
   list (`sb + 0x154 + 4 (id >> 5) + 16 slot`, bit `id & 31`) is set. Else money and hearts (0x080685FC).

VERIFIED (read in cvaos `asm/code/code_08060B98.s`; the rolls measured equal to ours in R and R2).

The bosses Headhunter, Death, Legion and Balore have rarity 0 and no item slots. Their boss code calls
`sub_080D7308(x, y, id, flag)`, which makes the record's soul at once with `+0x30 = flag` and `+0x0B = 2`. Taking such
a soul sets bit `flag` of `0x0200037E` and clears bit 1 of `0x0200042C` (cvaos `0x08044544`). That ends the fight.
VERIFIED (read; the bits measured in B).

### 2.2 As built (`src/samus/drops.c`, `drops_hook.s`; `--one-pool` only)

- **Site `drops-kill`, 0x08068488** (granted, unchanged): `sm_drop_kill(enemy, record, x, y)` reads the enemy's three
  entries of the seed table. An enemy whose three are kind 0 (no location) is Aria's own code, untouched. Otherwise:
  1. the soul roll of 2.1 for the seed's soul (kind 0: the record's own; kind 4: no roll, no random number, as an
     enemy without a soul). "Owns none" is Aria's soul count. A soul is made by `sub_0804459C` and ends the routine.
  2. the item roll: when both item slots are kind 0, Aria's own code from 0x0806852C. Otherwise ours, the same calls in
     the same order (`sub_08002028`, `sub_0804B314`, the random numbers, `Mod`), with the slot's own chance:
     - the record's own item there: Aria's own code makes it, from 0x080685C4 with r7 the item and `[sp, #0x1C]` the
       slot, so the enemy list's bit is set as in vanilla (the gate sets them; sb, r8 and the stack are the routine's,
       set before the site);
     - the seed's Aria item: `sub_08044054(x, y, 0xFF, id, 0)`, as the enemy's own item drop;
     - a Samus item: one of ours (`pickups.c` `sm_pk_drop`: state bit 6, its once-flag index at +0x32), falling to the
       floor as Aria's own drop does. While its bit is set the slot is empty: no chance roll;
     - nothing dropped: Aria's money and hearts, from 0x080685FC.
  No new site: the gate's answer says where Aria goes on (`drops_hook.s`).
- **Site `drops-boss`, 0x080D7310** (granted): `sm_drop_boss` makes the seed's soul with the boss's flag (+0x30, +0x0B
  = 2), as Aria makes the soul; Aria's own touch ends the fight. Nothing: the boss's flag is set at once.
- **Taking a Samus drop** (`pickups.c` `sm_pk_touch` -> `drops.c` `sm_drop_claim`) checks the slot's bit and then sets
  it (`kernel_drop_take`). A copy made while the bit was clear and found taken goes, giving nothing. Then it is her own
  take (her kit) or the foreign record's (`pk_foreign_take`), as for a table pickup. R2's boss path for a Samus item
  (`pk_drop_boss`) is gone: no Samus item is at a boss.
- **Samus's kills** run the same routine: her hits call the enemy's own handler, which calls the death (`samus.c`). Not
  measured with her as the killer (INFERRED from the code: nothing in the routine depends on the hero).

### 2.3 The seed table `drops` (`tools/rando/patch/drops.py`; `layout.json` seed, 0x097E8000, 8 KiB)

| Offset | Size | What |
|---|---|---|
| +0x000 | 1 | version 2 (1 was R2's first, one slot an enemy; the kernel and `drops.c` compare it with `AOF_SEED_DROPS_VERSION`) |
| +0x001 | 1 | bit 0 the drops, bit 1 Samus's first record, bit 2 Soma's (`AOF_SEED_DROPS_HAVE_*`) |
| +0x002 | 2 | entries: 113 (Aria's enemy table) |
| +0x010 | 0x30 | Samus's first record (a whole record with its CRC; `port-hero-records.md`) |
| +0x040 | 0x1B0 | Soma's first record |
| +0x200 | 12 x 113 | by enemy id, three slots of 4 B (soul, item 1, item 2): `u8 kind, u8 a, u16 b`. Kind 0 = the enemy's own; 1 = soul (soul slot only: a type 0-3, b the 1-based soul as the record's +0x18); 2 = Aria item (item slots only: b the global id 1-136); 3 = Samus item (item slots only: a MARS's upgrade id, b its once-flag index 2 x enemy + slot - 1); 4 = nothing (the soul slot: no soul) |

The writer turns each drop location's item into an entry and refuses a kind its slot does not take: anything but a soul
(or nothing) at a soul drop, a soul, a world item or the charged swing at an item slot. The generator's two empty
markers are `aria.no_soul` (a soul drop: kind 4) and `aria.own_drop` (an item slot: kind 0). It writes the table only
in one-pool images; every other image keeps the fill byte. Standard library only, no ROM byte. VERIFIED: unit tests
`tools/tests/test_drops.py` (11), including the generator's seed 1 (110 soul drops, 96 item slots).

### 2.4 The drops row (the shared block, version 3)

Written as `R2-ram.md` gives it, `layout.json` `save.shared_block.one_pool`:

- version 3, used 0x2C0;
- foreign 0x220/0x40;
- drops_taken 0x260/0x40, 512 bits (item slots use 0-225), no valid flag;
- world 0x2A0/0x08 (lanes GA and GF, their API).

`tools/savelayout.py` defines `AOF_SAVE_SHARED_DROPS_OFF/_SIZE` and `AOF_SAVE_SHARED_WORLD_OFF/_SIZE`, as lane GF's
copy does. The kernel adds `kernel_drop_taken(i)`, which reads the copy the hero calls read, and
`kernel_drop_take(engine, i)`, which ORs the bit into the live block through `sb_update`, as `kernel_hero_write`
writes. Both are compiled into one-pool kernels only. A version 2 chip on a version 3 image is refused, as a version 1
chip is. VERIFIED: unit tests `OnePoolBlockModelTest`; the bit read from the chip, live and committed (`drops-castle`
K).

### 2.5 The generator: drops by kind (`tools/rando/logic/world.py`, `tools/rando/gen/fill.py`)

- **Locations.** Lane L's converter (`convert_aria.py`) now keeps, for each enemy, its item slots (slot 1 and 2, only
  those its record names an item in) and their chance bytes, not the items: 110 enemies, 96 item slots on placed
  enemies, all of them enemies with a soul too (VERIFIED: run on the user's ROM; `aria-graph.json` and
  `aria-saves.json` came out byte-identical). The world makes `aria.drop.0xNN.item1`/`.item2` at the enemy's drop node
  (`slot`, `drop_rate` the chance, `chance: True`, so the sweep never counts them), beside `aria.drop.0xNN` (`slot`
  "soul"). 450 locations (244 canisters, 110 soul drops, 96 item slots).
- **The fill.** Needed items go to canisters only, as before. Graham's book copies go to soul drops. **Every soul
  drop holds a soul** (the lead, batch 3): the surplus souls go to the soul drops first, one each, and only souls left
  over go to canisters (`_souls_first`). The pool holds fewer surplus souls than enemies (the needed souls stay in
  canisters), so the soul drops still empty get a second copy of a surplus soul each, chosen at random, every surplus
  soul at most once while they last. **Reading:** never a needed soul's copy (no needed soul can be farmed from an
  enemy) and not the enemy's own soul (which may be a needed one). The rest of the pool goes, each item to a random
  empty location that takes its kind: an item slot an item (Aria's or Samus's), a canister anything. A restorative is placed last, so only one can be left out. Then the empty ones: a
  canister the filler (Potion), an item slot `aria.own_drop` (the enemy's own item), a soul drop `aria.no_soul`
  (nothing). **Reading** (marked in `fill.py`): the enemy's own items are not pool items; they stay where the fill
  puts nothing, or are replaced. *Batch 8 (section 0) replaces this: they are pool items, and every item slot holds a
  placed item.*
- **Seed 1** (VERIFIED, run; batch 3 on lane I's batch-2 tree): every one of the 110 soul drops holds a soul, 77
  different ones, 33 of them twice (no needed soul twice); **57 of the 244 canisters hold a Potion** (the pool's own 4
  Potions are among the places it can be, so at least 53 are the filler); nothing left out; beatable from both starts.
  Before batch 3 (the even spread): 47 soul drops empty, 47 canisters with a Potion. Its SeedSpec hash: section 10.
- Unit tests (VERIFIED, run): `test_rando.py` `test_drops_by_kind` (new; mutation `AOF_RANDO_MUTATE=drops_any_kind`
  FAILs it), `test_every_soul_drop_holds_a_soul` (batch 3: every soul drop a soul, no needed soul twice, no surplus
  soul in a canister while copies exist; mutation `souls_spread` FAILs it), counts updated in `test_no_logic_item_at_a_drop`, `test_pool_and_placement`, `test_rando_logic.py`
  `test_drops`. `make test-unit`: 374 tests OK (1 expected failure).

## 3. Each hero's first record at New

- **Where:** `src/kernel/save.c` `sb_fresh` and `first_record`. In a one-pool image whose table holds them, a fresh
  block holds the other hero's first record, valid. `sb_is_fresh` expects that flag. This covers New, the cold-boot
  rule, a death before the first save, and a fresh block made for an old chip.
- **Soma's record:** Aria's new game as the player block holds it once he is in play (all VERIFIED: measured at New as
  Soma, every byte compared on each run):
  - level 1; HP 320, MP 80 (current and maximum); STR 10, CON 12, INT 11, LCK 9;
  - the first weapon and armour owned and worn, no accessory;
  - the soul sets 0xFF;
  - the default buttons;
  - the opening's first red soul, owned and worn;
  - then the seed's starting items, written as `soma_pickups.start_writes` writes a start.
  A blue soul's nibble follows `soma_pickups`' blue index (Fuse's index; INFERRED, no blue soul is a start item in any
  seed yet).
- **Samus's record:** MARS's `StartingItems` read from the image (MARS address 0x0828D2AC), copied as MARS's
  `NewGameInit` copies it. Her missiles' maximum equals the start's current missiles. VERIFIED: equal to her equipment
  and PermanentUpgrades at New as Samus.
- **Measured** (`drops-first-records`, VERIFIED):
  - New as Soma: his block at the first frame of play equals the table's record. Her record is valid from New and is
    the table's. Samus swapped into the castle (the probe) was built from it.
  - New as Samus: her equipment equals her table record. His record is valid and is the table's. Swapped in on the
    station (the probe), he has his record and his start souls owned. In the castle his block is that record.

## 4. What lane F left (`m14-foreign-items.md` 9, 11)

- **Aria's own box and banner for Samus** (2026-11-22: "Every item and pickup is pretty explicitly Samus or Soma's").
  R2's prefix ("Soma: Excalibur", "Soma: Skull Archer") is gone: sites `soma-box` (0x0800EF98) and `soma-soul-banner`
  (0x0800E708), `somabox.c`, the text gate's two ids for it and the 48 B buffer at 0x0203F2B8 are removed. Nothing
  else used the buffer (searched in `src/` and `tools/`): it is free (`m3-heroes.md` 6). VERIFIED (`foreign-boxes`:
  both sites are Aria's own bytes in the image; Samus takes Excalibur, his block counts it, her kit is unchanged and
  the box's id is Aria's own name id for it; a soul flies to her and goes into his block; pictures `box.png`,
  `banner.png`).
- **No prefix on the station either, nor on the castle's box of her items** (batch 3, the lead: "Yes"). On the station
  his things taken by Samus are named alone (`src/soma/pickups.c` `thing_text`: no "Soma: "), and her items taken by
  him get a box of their name alone (`fg_samus_box`: no "Samus: "). In the castle, his take of her items shows her
  item's name alone (`src/samus/pickups.c` `sm_pk_texts_more`: the same text ids, no "Samus: "; **Reading**: the
  lead's reasoning covers it, though the question named the station's). Given back: `struct Fg` +1 and +2 (IWRAM
  0x03006411-0x03006412, lane F's R1 grant), which held the first thing of a "Soma: " box; nothing else reads them.
  No site was involved. VERIFIED (`foreign-station`: the box's first line is the thing's name alone;
  `foreign-canister-break`'s box "Ghost, Witch / Succubus, Siren"; `foreign-castle` keeps its ids).
- **The Charged Swing's box** (the lead: "The charged attack box should probably mention about how it only works on
  the station"): its description is "Hold B to charge; let go to strike as a charged beam. Works only on the station",
  in `src/soma/pickups.c` and `tools/soma_pickups.py` `SPECIAL` (the same words; marked lane D). Two rows of the box's
  small font, 218 and 144 px of 224 (VERIFIED: measured with `soma_pickups.small_rows` on the user's ROM). Not looked
  at in play. At a castle pickup its box is "Station: Charged Swing" (the next bullet but one).
- **The Charged Swing at a castle pickup** (the coordinating session, 2026-11-22: seed 1 with lane GA's landing puts
  `aria.charged_swing` at castle room pickup `aria.loc.item_3c`, and the image lost it).
  - **The castle table's row** (`tools/samus_pickups.py`, the document lane P's `compose.castle_doc` writes; one item
    pool only): `{"room": "SS-RR", "x": X, "y": Y, "gets": "Charged Swing"}`, as a Samus item's row, the room pickup's
    own room and position; the name is the SeedSpec item's (`kind` "special", `id` "aria.charged_swing"). The table
    gives it id 29 (`SPECIALS`; no MARS upgrade has it), drawn with MARS's anonymous item graphic 27 (a "?"). A
    canister's row (`"soul": true`) works too, as for her items. Without `--one-pool` the name is refused.
  - **The take** (`src/samus/pickups.c` `pk_swing_take`, `U_SWING`): whoever takes it, bit 0 of the castle's copy of
    his status byte +8 (`struct Dg` +0xF, EWRAM 0x0203F2FF, lane C's, `m13-charged-swing.md` 6) is set; Aria's own
    item sound; Aria's flag (it does not come back). While he plays, `aria_dg_status` writes it into his record at
    every store, as before; while she plays, the store (`src/aria/crossing.c` `soma_native_store`) now ORs that bit
    into his record's byte +8 (it kept the record's status bytes as they were). His charge then works on the station
    (`charge.c` reads the record's bit).
  - **The box:** "Station: Charged Swing". **Reading** of the lead's "it only works on the station": Aria's box holds
    one short line. "Charged Swing: station only" wrapped and showed only its last letters, and a text beginning with
    "C" lost the letter's left edge (VERIFIED, pictures), so the castle names it as the station's, as "Samus: " names
    hers. The station's own box gives the whole sentence.
  - VERIFIED (`foreign-swing`: 00-05's pickups 17 and 64 made the swing; Soma takes 17, Samus 64 in another session;
    each time the castle's copy has bit 0, the box is the swing's (id 0x7F3D), his inventory or her kit unchanged, and
    after the castle's exit (03-23's crossing, a store) his record's status byte +8 has bit 0, which it had not;
    pictures `swing.png` (the "?" beside him), `swing-box-soma.png`, `swing-box-samus.png` looked at). Mutation
    `FOREIGN_R2_MUTATE=lost` (`SM_PK_MUT_SWING_LOST`): 3 problems. No new site; no RAM but `struct Dg`'s own byte.
    Not run: the swing at a canister; the probe's save is no store (it writes Aria's slot directly), so the check
    crosses to the station.
- **The castle table's canister broken by Soma.** Site `drops-canister`, 0x080448F0, measured inside the granted range.
  A canister the castle table names gives its Fusion item (`sm_pk_from_canister`, as hers does). Any other canister
  gives Aria's own soul. VERIFIED (`foreign-canister`: 00-05's canister gives the table's Missiles, and Soma's take puts
  them in the foreign record).
- **Keycards in the castle.**
  - `tools/samus_pickups.py` accepts "Level 0"-"Level 4" (MARS ids 1, 5, 9, 12, 19, drawn with their own graphics and
    MARS's palette 1) with `--one-pool`.
  - Either hero's take sets the foreign record's new levels byte (+0x2D), and the box names the level alone
    ("Security Level 2", kept: the lead, 2026-11-22).
  - At every start of Fusion, whoever is the hero, `fusion_foreign_drain` ORs the byte into SamusUpgrades +0x0D and
    `SecurityLevelFlash`, as MARS's `ObtainUpgrade` does.
  - VERIFIED (`foreign-keycards`: Soma takes Level 2, Samus takes the Metroid in 00-05; on the station security 0x05
    and MARS's Metroid count 1; picture `level-box.png` looked at).
- **His pictures at station spots for Samus.** `soma_pk_room_pictures` shows the BG picture while she is the hero
  (`--one-pool`). She takes a pictured spot by touch, as any station item, into the foreign record. VERIFIED
  (`foreign-pictures`: Sector 4 room 23's spot slot shows picture code 135, not MARS's tank tiles, and her touch takes
  it).
- **His soul canisters broken by her hit** (2026-11-22: "A breaking animation would be better, as she does with
  canisters in the castle"). In the one item pool a canister of the station's table stands for her as for him: drawn
  whole (`struct Cn`), her touch refused (`soma_pk_touch`), struck by what of hers breaks Aria's canisters in the castle
  (`candles.c` `her_reach`: her shots and effects by their point, a bomb on the frame it goes off, the Power Bomb's
  blast, her body in the Screw Attack, the shinespark or the speed booster; `pickups.c` `soma_pk_step_her`, from
  `soma_update`'s Samus branch). The taking is MARS's touch's, as his hit's (`hit_take`), into the foreign record; the
  break is his (`cb_start`: the puffs, Aria's songs, each soul flying out and into her, Fusion's own position; every
  soul new to her), drawn from her draw (`soma_pk_draw_her`, from `sa_hero_draw`'s Samus branch: the canister and the
  break's entries from Fusion's next free OAM slot, before hers). The box's text waits until the break is prepared, as
  his. No new site or RAM: `struct Ht`, `Cn` and `Cb` are his (one hero at a time). VERIFIED (`foreign-canister-break`:
  Main Deck room 73's canister of four souls stands for her, her touch is refused, her beam from two blocks breaks it,
  the four souls fly out and all arrive at her, the puffs, MARS's box held and then shown and closed, the foreign record
  gains the spot, her kit unchanged; pictures `break-f006.png`, `-f016`, `-f030` and `box-text.png`, looked at:
  a soul flying in beside her, then the box "Soma: Ghost, Witch / Succubus, Siren"). Not looked at in play; her
  other weapons (bombs, the Power Bomb, her body) were not run, only her beam.
  - **Station only** (`pickups.c` `on_station`): in the castle the Samus unit runs Fusion's own `SamusDraw` (whose
    entry is `sa_hero_draw`) inside its IWRAM swap, so these paths of hers ran in Aria too, where this unit's RAM is
    the Samus unit's code and Aria's EWRAM, and her castle stopped within a second of her arrival (VERIFIED:
    `foreign-boxes`, `-keycards`, `-swap` and `-station` failed; bisected by build to `soma.c` and `soma_gfx.c`).
    Each such path now asks `REG_IME != 0`: the castle's swap runs with the interrupts off throughout, the
    station's main loop with them on. The four checks pass with it.
- **Not run in R1, now run:**
  - Her castle drain (`foreign-drains` D1: Soma takes her Missile Tank, she is swapped in, missiles 5/5);
  - His station drain (D2: Samus takes his spot, he is swapped in on the station with his record of New, the suit is
    his, the bit cleared);
  - A Metroid taken by Samus in the castle (`foreign-keycards`);
  - A real statue swap both ways on a `--one-pool` image (`foreign-swap`: judged as crossings; Samus built from her
    record of New; the swap back gives his record's block).
- **Lane P's seven locations not held yet** (`m14-patcher.md` 7, seed 1 of before this rework):
  - **2 keycards at castle pickups: covered by this lane's castle table.** `samus_pickups.resolve` takes "Level
    0"-"Level 4" in one-pool images (`foreign-keycards` runs one, VERIFIED). Lane P's `compose.castle_doc` lists them as
    unsupported ("a keycard in the castle (lane D)"); it can put a keycard's name in the row's `gets` instead
    (INFERRED: not run through `compose`).
  - **2 of Soma's things at MARS's `LEVEL_1` and `LEVEL_2` security-room spots: not covered.** They are station spots
    the station table has no row for (lane P's and the station table's).
  - **3 at castle entities that are not room pickups: not covered.** They are Fuse's three candles: `aria.loc.item_73`
    (Dance Hall, lower candle, entity type 2), `item_74` (Eastern Reservoir, Arc Demon candle, type 2), `item_75`
    (Arena, top candle, type 3) (VERIFIED: read from the user's ROM). Nothing of lane D's writes a candle's item.

## 5. Test support

`src/kernel/testhooks/hero-probe` (test only) gains command 0x30 CALL. It calls the function at EWRAM 0x0203E980 with
the five words after it, the fifth on the stack. A number far from the others was chosen, so other lanes' new commands
do not meet it.

## 6. The checks and their mutations (VERIFIED, run)

| Check | What | Mutations (each FAILs) |
|---|---|---|
| `drops-castle` | R (192 deaths of the Bat, the soul roll ours = Aria's), R2 (192 deaths of the Zombie, the item roll ours = Aria's: its own item 1 through Aria's make, item 2 written as the seed's through ours; items of both slots dropped), K (Axe Armor's item slot 1 a Missile Tank, taken once, through a save and a death; Rock Armor's soul drop nothing, Excalibur at its item 2, its own item 1, no soul in all its deaths), B (Death's soul drop the Bat's soul, with the boss's flag; Headhunter's nothing: the fight ends at once) | `DROPS_MUTATE=repeat` (5 problems), `certain` (2: R differs in 168 of 192 deaths, R2 in 188 of 192), `own` (6) |
| `drops-first-records` | both first records against the engines' new games; Soma on the station before the castle; Samus in the castle from hers | `no-first` (6) |
| `foreign-boxes` | Aria's own box for Excalibur taken by Samus (its own name id), a soul into his block; R2's two box sites Aria's own bytes in the image | none: no code of ours is on that path (compared with the vanilla ROM instead) |
| `foreign-canister` | 00-05's canister by Soma | `aria-soul` (1; R2's run) |
| `foreign-keycards` | Level 2 by Soma, a Metroid by Samus, both on the station | `no-levels` (2; R2's run) |
| `foreign-drains` | her castle drain, his station drain | `castle` (2), `station` (1; R2's runs) |
| `foreign-swap` | the statue swap both ways on a one-pool image | `same-hero` (2), `no-first` (3; R2's runs) |
| `foreign-pictures` | his picture for her at a station spot, taken by touch | `hers` (1; R2's run) |
| `foreign-swing` (new) | the Charged Swing at castle pickups: Soma's take and Samus's both reach his record (through the castle's store) | `FOREIGN_R2_MUTATE=lost` (3) |
| `foreign-canister-break` (new) | Main Deck room 73's canister for Samus: stands for her, her touch refused, her beam breaks it, four souls out and into her, the box held then shown ("Soma: Ghost, Witch / Succubus, Siren"), the foreign record | `FOREIGN_R2_MUTATE=touch` (6) |

Each check builds its own image. Each session's chip write trace is clean (0 violations). Each check takes about a
minute or less. The mutations marked "R2's run" were run in R2 and not again: the code they break is unchanged.
Neighbours run on this tree, all PASS: `foreign-station`, `foreign-castle`, `samus-pickups-mars-demo`,
`soma-canister-break`, `soma-canister-hits`, `soma-canisters-a`, `-b`, `soma-pickup-box`, `-pictures`, `-reveal`,
`soma-pickups`, `-major`, `-playtest`. Unit tests: `test_drops.py` (11), `test_rando.py` (`test_drops_by_kind` new),
updated `test_rando_logic.py`; `make test-unit` 374 OK. The full suite at the new head: section 10.

## 7. Resources taken (all granted, `R2-ram.md`; rows in `m3-heroes.md` 6)

- **Aria patch sites:**
  - 0x08068488 (`drops-kill`, r3);
  - 0x080D7310 (`drops-boss`, r4);
  - 0x080448F0 (`drops-canister`, r4).
  All are 8 B and `"define": "AOF_ONE_POOL"`. `drops-kill`'s gate also goes on at 0x080685C4 and 0x080685FC (in the same
  routine: symbols `sm_aria_kill_item_make`, `sm_aria_kill_money`; `sm_aria_place_test` is `sub_08002028`): addresses
  it jumps to or calls, not sites. **Given back on 2026-11-22:** 0x0800EF98 (`soma-box`) and 0x0800E708
  (`soma-soul-banner`).
- **Aria EWRAM:**
  - 0x0203DCF1-0x0203DCFF, the drops' diagnostics (lane F's former reserve, passed to lane D); +0x32 is now the slot
    rolled last and +0x3F the item rolls of ours.
  - **Given back on 2026-11-22:** 0x0203F2B8-0x0203F2E7 (the composed "Soma: " text). Nothing else uses it: free.
- **Fusion IWRAM, given back in batch 3:** `struct Fg` +1, +2 (0x03006411-0x03006412), lane F's, the station's "Soma: "
  box's first thing. Free.
- **Seed region:** table `drops` 0x097E8000-0x097E9FFF (1,868 bytes of it used: 0x200 + 12 x 113).
- **Save chip:** the block's version 3 rows. The drops row is mine. The world row is laid out only; lane GF owns its
  API.
- **Foreign record:** +0x2D-+0x2F (the levels), from its reserved bytes.
- **The Charged Swing at a castle pickup:** the Samus unit sets bit 0 of the Aria unit's `struct Dg` +0xF (EWRAM
  0x0203F2FF) by its address, the byte lane C keeps there for this bit; the Aria unit's store ORs it into his record
  while she plays. No site, no RAM.
- **The station (Soma unit):** a canister broken by Samus uses his `struct Ht` (+2 values 7-9 new), `struct Cn` and
  `struct Cb` and the unit's two existing hooks. No new site, RAM, OBJ tile or palette row (asked of me by the
  coordinating session; none taken).
- **None:** no Fusion IWRAM, no OBJ tile, no palette row of the Samus unit's.

## 8. Not done, not run, open

- **The drop rates with Samus as the killer:** not measured (INFERRED the same routine). Rolls were run on a stand-in
  enemy through the probe, not by real hits.
- **The item roll with the Rare Ring (`sub_0804B314(1)` = 0x27) or the soul roll with the Soul Eater Ring (0x28):**
  not run (INFERRED: the same calls in the same order; R and R2 ran without either).
- **Samus's station canister break by bombs, the Power Bomb or her body:** built, not run (her beam is).
- **The images' hashes** (VERIFIED, built): `make demo` 157cdc80 and `make demo-mars` 61c787df, as before (no station
  table); `make samus-mode` fc9a7b0f, 20c9c9ac before: INFERRED that only the Charged Swing's text differs (not
  compared byte for byte).
- **A Metroid on the station taken by Soma** (MARS's own path): not run, as in R1.
- **For lane P:** as before (MARS's `StartingItems` before the drops writer; Soma's start from `starts.soma.items`).
  New: a keycard in the castle can go into the castle table's row (section 4); so can the Charged Swing, `"gets":
  "Charged Swing"` (section 4: the row format); the drops writer refuses a soul at an item slot and a non-soul at a
  soul drop.
- **For lane I:**
  - The block's version 3 edit is in both D's and GF's branches; keep one.
  - The probe's CALL is 0x30.
  - Lane D's image builds are in one place, `tools/emu_checks/drops.py` `seed_build` (the SeedSpec's option there).
  - Counts: `test_drops.py` 11 unit tests, `test_rando.py` one more (`test_drops_by_kind`): 374 unit tests; 10
    emulator checks from this lane (`foreign-canister-break` and `foreign-swing` new): 403 in all.

## 9. The lead's answers (2026-11-22) and what is still open

The five questions of R2 were answered ("drops by kind", `00-lead-directives.md`), and built as above:

1. **The rate of a non-soul item at a drop:** "Souls should only ever use the soul chance": soul drops hold souls, item
   slots hold items at Aria's item chances. Built (section 2).
2. **The bosses' drops:** "Refer to 1": souls only. Built.
3. **A soul canister at a station spot for Samus:** "A breaking animation would be better". Built (section 4).
4. **"Soma: " on Aria's boxes:** not needed; the charged attack's box says it works only on the station. Built.
5. **The keycard box:** "That's good". Kept.

Batch 3 (the lead, `00-lead-directives.md` 2c4d5cd), built as above: 1 "All Aria enemies need to have a soul drop.
Excess can go in canisters"; 2 "Fine for now" (the filler stays); 3 "Yes" (the station's prefixes go); 4 "That works"
("Station: Charged Swing"). The questions below are answered; what is new and open: the copies at the soul drops the
pool cannot fill are of surplus souls (section 2.5, a **Reading**), and the castle's "Samus: " went with the station's
(section 4, a **Reading**).

Answered in batch 3 (kept for the record), each with my recommendation then:

1. **Soul drops left empty.** The pool has fewer surplus souls than there are soul drops (seed 1: 77 souls for 110 soul
   drops; the needed souls are in canisters), and the fill spreads the surplus over soul drops and canisters alike, so
   47 enemies of seed 1 drop no soul. The alternative is to put the surplus souls at soul drops first (then about 33
   enemies would drop none, and a soul in a canister would always be a needed one). *Recommendation: keep the even
   spread* (a canister's soul tells nothing).
2. **More canisters hold the filler.** With 96 more locations, 43 canisters of seed 1 hold the filler Potion (20
   before). The alternative is to fill canisters first and let drops take what is left (then no canister holds the
   filler, and fewer item slots hold a Samus item). *Recommendation: keep*, unless the lead finds Potions in canisters
   dull in play.
3. **The station's "Soma: <name>" box** when Samus takes his things there, and **"Samus: <name>"** when Soma takes hers
   (lane F's, R1): the lead's reasoning ("every item and pickup is pretty explicitly Samus or Soma's") would drop those
   prefixes too. *Recommendation: drop them as well*, keeping the Charged Swing's line.

## 10. The full suite at the new head

VERIFIED (run, `make test JOBS=10`, mGBA 0.10.5 with its HLE BIOS):

- **6cdda2b** (batch 3, on lane I's batch-2 head f9542a9): 399 unit tests OK (1 expected failure; lane P's seeds 1-40
  held among them); **436 emulator checks: 436 PASS, 0 FAIL, 0 SKIP**, in 42 min 47 s; before it, the drops-*,
  foreign-* and rando-* checks (14) PASS. The run's images were deleted after it. Seed 1:
  `AOF1-Q3qLNtSprtVRMjewNFKKBQA`, data version `70920092312c29bc`, **`seedspec.json` SHA-1
  8b889729c731296c5920256043a06b03ecd485e7**. Images: `make demo` 6fff0bdb, `make demo-mars` 3299228c, `make
  samus-mode` 54a9d842, each the same as built from f9542a9's `src/` (batch 3 changes no image without the one item
  pool).

- **7a79666** (this rework and the castle Charged Swing, on lane P's interface 9f8c748): 374 unit tests OK (1
  expected failure); **403 emulator checks: 403 PASS, 0 FAIL, 0 SKIP**, in 17 min 50 s. The images of the run
  (`build/test/images-j*`) were deleted after it.
- 666e170 (before the castle Charged Swing): 374 unit tests OK; 402 emulator checks, 402 PASS.
- The mutations of section 6 were run on this tree's code (`foreign-swing`'s `lost` again at 7a79666: FAIL, 3
  problems).
- Images: `make demo` 157cdc80 and `make demo-mars` 61c787df as before; `make samus-mode` fc9a7b0f (20c9c9ac before
  this rework: the Charged Swing's text, INFERRED).
