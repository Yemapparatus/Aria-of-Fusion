# The playtest batch after R2: Soma on the station, and the hatch (lane PB)

Lane PB of the playtest batch after round R2 (2026-11-22). Three of the lead's notes on R2's seed 1
(`00-lead-directives.md`, "2026-11-22: three answers, the R2 seed's playtest notes, swap anywhere"):

> * Soma should not have slide on the station by default, and air slide should be linked to it
> * Soma shouldn't have a starting red soul anymore, since red souls act as missiles now. Make sure missile blocks are
>   weak to all red souls, I was unable to break a missile block with Giant Skeleton
> * I entered a door in Fusion, then turned around instantly as the hatch was closing again and I got stuck in the
>   hatch and softlocked

Base: m1 at 8ee230b (R2 batch 3), merged into the lane's branch before the suite. Addresses are vanilla.

## 1. His slide on the station only from Skeleton Blaze, the air slide with it

**What it was** (VERIFIED by reading `src/soma/hero.c`, `soma.c` and `tools/build_combined.py` `RANDO_OPTIONS`): the
Soma playtest mode's station rules (the lead, 2026-11-17: "Free back dash, no free slide"; the slide begun in the air,
m8-soma-mode.md 17; the Buer hop, 2026-11-18) were built only into images with `AOF_SAMUS_MODE`. The randomizer's
composition is not the playtest mode, so a randomizer Soma got the visitor's grant (`SOMA_VISITOR_ABILITIES` 0x03:
back-dash and slide) from New, had no slide in the air at all and no Buer hop.

**Fix.** `numbers.h` `SOMA_OWN_MOVES` = `AOF_SAMUS_MODE || AOF_ONE_POOL` (the one item pool: every randomizer image)
replaces `AOF_SAMUS_MODE` at the three places: the grant (`hero.c`: the back-dash only, the slide from his record's
Skeleton Blaze, owned and switched on), the slide begun in the air (`soma.c`: with the slide's bit, before a one-tile
opening), the Buer hop (`soma.c` `hop_wanted`). Lane X2's slide out of a passage he is stuck in (`passage_stuck`) is
untouched and holds in every image. The Buer hop came with the same switch (Soma's answer to the bomb jump into a
lidded one-block hole, which the logic's `Can Use Bombs` with the slide stands for); the lead (2026-11-22, answer 4:
"Yes") keeps it.

**The logic** (VERIFIED by reading): nothing counted a slide he does not own. `tools/soma_logic.py` gives `slide` only
for Skeleton Blaze or the Giant Bat (`GATE_SOULS["slide"]`; the walker's slide on the ground and in the air both ask
`kit["slide"]`), the capability table translates `fusion.MorphBall` to the same two souls, and a Fusion passage asks
`fusion.MorphBall` of either hero (`world.py`). Unchanged.

**Check** `soma-own-moves` (MARS base; a one-pool image with both tables, the way back and New as Soma at the castle's
start, as the randomizer's): with no Skeleton Blaze his abilities are 0x09 (Grave Keeper, Kicker Skeleton), DOWN+A
never slides, no slide in the air before a laid one-tile opening; with Skeleton Blaze in his record 0x0B, DOWN+A
slides, one slide in the air (10 frames of the slide's body off the ground), and DOWN, R with Buer one hop.
VERIFIED: passes; mutations `slide` (`SOMA_MUT_MODE_SLIDE`), `noairslide` (`SOMA_MUT_NO_AIR_SLIDE`), `nohop`
(`SOMA_MUT_NO_HOP`) each fail it at the step named (run 2026-11-22, `build/mut-own-*`).

## 2. No red soul from New; every red soul breaks missile blocks

### 2.1 The opening's red soul

**What it was** (VERIFIED by reading and by the check): Aria's opening in 00-00 leaves Soma the first red soul (soul 0,
the Winged Skeleton, owned once and worn: `m1-aria-track.md` 2.3). In the randomizer New as Soma starts at the
castle's start, whose arrival plays the opening, so the scene gave it him; a start anywhere else gave it in
`crossing.c`; and lane D's first record (the hero who does not start, `tools/rando/patch/drops.py` `SOMA_NEW_GAME`)
copied it (+0xC0 low nibble 1, +0x0D 1). The generator's starts (`settings.py`: Grave Keeper) and the station table's
(`seeds/soma-pickups.json`: Grave Keeper, Kicker Skeleton) hold no red soul; `seeds/soma-demo-100.json` is the demo
images' only (no randomizer code reads it).

**Fix** (one-pool images only; the playtest mode and the demos keep Aria's opening as it is):
- `src/aria/crossing.c`: a start elsewhere no longer gives the soul. At the castle's start the opening's script
  (script 3) gives it inside one of its own steps (VERIFIED by `soma-own-moves`: undone with no door passed), so
  `mode.c`'s scene hook (`AOF_WAY_BACK`, which every randomizer image has) takes soul 0's count and the worn red soul
  before each step of that script and `aria_opening_soul_undo()` undoes only what the step gave. The lead (2026-11-22,
  answer 5: "Yes") put the Winged Skeleton into the pool as one more red soul (`tools/rando/gen/data/pool.json`, red
  souls 0-54; seed 1 places it at the Forbidden Area's Joyeuse spot), so a Winged Skeleton a pickup or a drop gives
  stays his (the first build's drop at every door and after every step is gone).
- `tools/rando/patch/drops.py`: the first record has no red soul.
- `tools/soma_logic.py`: a Missile Geron needs a red soul owned (it was always his). The playtest mode's walk keeps the
  opening's soul in its start (`before`), as that mode's new game does.

**Checks.** `soma-own-moves` step `start`: after the opening his block owns no red soul and wears none, and a Winged
Skeleton then put in his block (owned and worn, as a pickup gives it) while the opening's scene still runs is his 60
frames later (VERIFIED; mutations `opening`, `ARIA_MUT_OPENING_SOUL`, and `dropall`, `ARIA_MUT_OPENING_DROP_ALL`, the
first build's rule, each fail it). Unit tests `test_soma_no_red_soul_from_new` (VERIFIED: fails
with `SOMA_NEW_GAME` given +0x0D and +0xC0 back, 2 failures) and `test_kit` (no Missile Geron from New).

### 2.2 Missile blocks against every red soul

**Measured** (spike `tools/spikes/m15-playtest-station/reds_missile.py`, Sector 1 room 21, each red soul thrown with
UP+B against missile blocks, clip 0x54, laid in the room's clipdata; VERIFIED 2026-11-22):
- the lead's case: the Giant Skeleton (byte 41) breaks **nothing** at a two-block wall right before him. Its skull's
  middle, the only point that met blocks (`reds.c`: the thrower's frame box was `aria_box(..., 0)`), rises from 26 px
  up to about 40 px over the floor while it passes the wall, so it goes over a block its 32 x 32 box covers;
- with the rule as it was (the check's ring layout below, mutation `point`), 18 of the 51 red souls with a hit broke
  no block at all: Rock Armor, Student Witch, Fleaman, Evil Butcher, Werewolf, Harpy, Une, Ukoback, Disc Armor,
  Ripper, Werejaguar, Weretiger, Biphron, Skull Millione, Gladiator, Red Minotaur, Balore, Killer Mantle. Their hit
  boxes met the station's sprites but not its blocks (only boxes passed `blocks` did), a thrown knife or dagger turned
  back at a wall's probe 5-6 px before its box, a runner turned round at one, and a fire made inside a block was
  deleted.

**Fix** (`src/soma/reds.c`):
- `aria_box`: every red soul's box is a missile to the cells it covers (`missile_box`), as its hit is to the sprites.
  The thrower's small box (the boulder, the dish, the bomb and grenade before their blast) keeps its own checked rule
  (`BOX_OWN_RULE`: its middle as it flies, the dish after the lead's 41 frames, the blast's box), which
  `soma-reds-thrower` measures; the Giant Skeleton's frame box is not that one and now breaks.
- `wall_hit`: a wall a soul's object meets (the room move's side probe, the knife's and the Harpy's dagger's probe, the
  Biphron runner's turn) takes a missile's hit before the object turns, stops, bounces or goes.
- `o4_made_in_block`: the Werewolf's and the Biphron's fire made inside a block gives it a missile's hit first.
- `REDS_MUT_BOX_POINT` restores the rule as before.

Four red souls have **no hit** at all (Aria's own: Killer Doll's decoy, Nemesis, Kyoma Demon's invincibility,
Chronomage's clock; combat.c's "souls with no box") and break nothing. **Reading:** they are not missiles.

### 2.3 The logic's missiles: the red souls that reach a block from every side

The lead (2026-11-22, answer 6): "Yes, logically, but all souls should break em": in play every red soul breaks
missile blocks (2.2), and the logic counts as missiles only the red souls that reach a block from every side.
**Measured** (spike `tools/spikes/m15-playtest-station/reds_sides.py` with the check's layouts; VERIFIED 2026-11-22):
each red soul against a block on one side at a time, `ahead` (a two-block wall right before him), `above` (the row
right over his head, over him and a cell each side) and `below` (the floor beside him, two cells before him and one
behind), up to three throws a side (some souls' ways are Aria's chance: the Slime broke the row over him on one throw
of two). Nine broke a block on all three: **Bat, Ghost, Tiny Devil, Cockatrice, Needles, Disc Armor, Slime, Mandragora,
Giant Skeleton** (`soma_logic.py` `MISSILE_SOULS`, `GATE_SOULS["missile"]`; the walk passes a missile block from any
side for them, as for the Slime before). The other 42 with a hit reach one or two sides (most go ahead and over him,
not down). Missile Gerons are sprites and stay any red soul with a hit (`HIT_SOULS`, 51; `kit["geron_missile"]`).
`make_caps.py`: `fusion.Missiles`, `fusion.MissileData` and `fusion.DiffusionMissileData` from `MISSILE_SOULS`,
`fusion.tpl.Can Kill Geron` and `Can Kill Stabilizer Geron` from `HIT_SOULS`; `capabilities.json` regenerated.
`python3 tools/soma_logic.py check` passes on `seeds/soma-pickups.json` (VERIFIED). Seeds 1-40: section 4.

**Then five, and the two power bombs** (the lead, 2026-11-23): "Lets remove Ghost, Needles, and Cockatrice from the
\"is missiles\" pool. I don't think they will be reliable enough. Also, Mandragora and Bomber Armor, as \"power
bombs\" shouldn't break missile blocks, only reveal them". `MISSILE_SOULS` is now **Bat, Tiny Devil, Disc Armor, Slime,
Giant Skeleton**. Mandragora and Bomber Armor stay his power bombs in the logic (`GATE_SOULS` "bomb" and "pbomb",
`POWER_BOMB_SOULS`). Missile Gerons are unchanged (`HIT_SOULS`, the 51 with a hit: a Geron is a sprite; the walk
already passes every Geron with a power bomb, so the two make no difference there). Capability table regenerated.

**In play** (VERIFIED by reading mf `block.c` and by the check): Fusion's power bomb (`CAA_POWER_BOMB`) reveals a
missile block (its clip value becomes the revealed tilemap value 0x8006, still solid: `BlockCheckRevealOrDestroy
NonBombBlock`) and breaks Power Bomb and bomb blocks; a missile block's weakness is the missile's alone. Mandragora's
end is Fusion's own power bomb (`combat.c` `md_blast_begin`; its scream breaks nothing since round 6), so it already
only revealed: the 2.3 survey had counted a reveal as a break. Bomber Armor's bomb is Fusion's power bomb too
(`sc_pb_blast`), but it was a missile to the walls it met (`wall_hit` in the move), at its middle as it flew, and in its
own blast's box when Fusion's could not start. Now (`reds.c`): its move hits no wall as a missile (`th_move_hit`), it
breaks nothing as it flies, and its own blast is a power bomb to its box (`th_pb_box`). Every other red soul with a hit
still breaks missile blocks (**Reading**: Ghost, Needles and Cockatrice too, by the lead's "all souls should break em").

**Checks** `soma-reds-missile-a` (bytes 1-28) and `-b` (29-55), vanilla base: each red soul in a ring of blocks one
free cell around him (and Needles, the Ukoback and the Giant Skeleton also at the two-block wall right before him;
the logic's nine on each of the three sides of 2.3, up to three throws a side): every soul with a hit breaks one within
240 frames, the Giant Skeleton breaks the wall, the four without a hit break none, the logic's missiles break one on
every side. VERIFIED: both pass; mutation `point` (`REDS_MUT_BOX_POINT`) fails both (8 souls in -a, 10 and the Giant
Skeleton's wall in -b; `build/mut-reds-point`); mutation `logic` (the Winged Skeleton judged as a logic missile: it
reaches ahead only) fails -a. Since the lead's 2026-11-23 answer the check tells a revealed block (0x8006) from a
broken one (any other value: 0 once it is gone), judges the five on every side, and judges Mandragora and Bomber Armor:
no block of the ring broken, at least one revealed (VERIFIED: both pass; each revealed the ring's 20 cells and broke
none). Mutation `pbmissile` (`REDS_MUT_PB_MISSILE`: Bomber Armor's bomb a missile as before) fails -b (Bomber Armor
broke a block of the ring; VERIFIED, `build/mut-reds-pb`). `soma-reds-thrower` still passes with
`BOX_OWN_RULE` (it failed on the dish's 41-frame delay and the boulder's landing before that rule; VERIFIED).

## 3. The hatch: not reproduced

### 3.1 Sector 2's save and navigation rooms (the lead's answer 7)

The lead (2026-11-22): "Between a save and navigation room I think sector 2, Soma". On both bases (spike
`tools/spikes/m15-playtest-station/s2_hatches.py`, the rooms' sprite lists and door lists read from each base ROM;
VERIFIED) Sector 2's navigation room is room 2 and its save rooms 1, 16, 38, 40 and 49; the one door between them is
room 2's right (door 8, block x 16) to room 1's left (door 7, block x 2), both HATCH_CAN_LOCK, the hatch at block x 15
in room 2 and x 3 in room 1. Every other sector's pair is the same shape (rooms 1 and 2).

Tried (spike `tools/spikes/m15-playtest-station/hatch_s2.py`, the probe's hand-over to Sector 2's elevator room 29,
through room 2 into room 1 and back, an attempt at each pass, `build/m15-s2/`; VERIFIED 2026-11-22), on the vanilla and
the bare MARS base (the randomizer's), Soma with Skeleton Blaze and the blue soul named:

| Way back (pressed n frames after the room change) | Bases | End of every attempt |
|---|---|---|
| walk (held from 0) | both | room 1 x 280 (in the hatch at x 243 when it shut, right of its middle: out by the room side) or back in room 2 |
| slide at 44, 47, 49, 51, 53, 55 | both (49-55 MARS) | back through into room 2 (x 901), or room 1 x 297-309 |
| back-dash at 44, 47, 49, 51, 53, 55 | both (49-55 MARS) | back through (room 2 x 901-919), or room 1 x 280-309 |
| jump at 0, 46, 50 | both (46, 50 MARS) | room 1 x 288-315 |
| the Giant Bat (R, then the way back) at 0, 44, 47, 49-55 | both (49-55 MARS) | room 1 x 280-332 |
| Black Panther (R and the way back) at 0, 44, 47, 49-55 | both (49-55 MARS) | back through to room 2 (x 776-912, down its slope), or room 1 x 280-440 |

No attempt left him in a shut hatch's block or unable to move. The navigation room's own hatches did not close behind
him on either base at the game's state from New (state 2, open); only the save room's hatch (x 3) closes. **A
navigation lock** (Fusion locks a navigation room's hatches at some story events, mf `sNavigationRoomHatchLockEvents`:
17 events lock Sector 2's): gEventCounter set to 0x4E (EVENT_PLASMA_BEAM_ABILITY_RECOVERED, both hatches) on the
vanilla base: entering from the save room and walking back, the hatch shut on him and put him back in the room (x 935);
on its navigation pad he took Fusion's navigation pose (0x36) and the event went on to 0x4F; after it he left by
the right door (a swing at its hatch, as at any shut hatch). On the MARS base the same events locked nothing (0x4E and 0x0D: the hatch stayed open, he
walked back through). **Not tried:** seed 1's own event counter on arriving there, the lead's exact keys, other
sectors' pairs, Main Deck's save and navigation rooms (no door joins one of each there).

### 3.3 The lead's own image, every sector (the lead, 2026-11-23)

The lead: "From the navigation room into the save room, then turned around in the save room and got stuck. Fairly
early in the seed." The image the lead played (seed 1, `AOF1-Q3qLNtSprtVRMjewNFKKBQA`, SHA-1 00b57066, from
`build/playtest` of the main checkout, copied to this worktree's `build/m15-lead/`; R2 batch 2's code, Soma with the
free slide as then). Spike `tools/spikes/m15-playtest-station/lead_save_room.py` (VERIFIED 2026-11-23, rows in
`build/m15-lead/`): New as SOMA, through the opening, Mina's "Go to the station?" and Yes (the image's own way, no test
unit), the release under the ship; then each sector's save room 1 loaded through its door from navigation room 2
(Sectors 1, 2, 3, 5, 6: room 1's left door, x 288 on arrival; Sector 4: its right door, x 928) as Fusion's area
connection loads a room (gCurrentArea, gLastDoorUsed, a black fade, gSubGameMode1 3), Soma as from New (Grave Keeper,
the free slide of that tree's code, INFERRED by reading it; no other soul), and the way back pressed from the room's first frame of play:

| Way back (frames after the first frame of play) | Attempts | End |
|---|---|---|
| walk, held from 0, 3, 6, 9 | 24 | in the save room beside the shut hatch (x 280 / 935), or back in room 2 |
| slide at 0, 2, 4, 6, 8, 10 | 36 | the same |
| back-dash at 0, 2, 4, 6, 8, 10 | 36 | the same |
| jump at 0, 3, 6; standing still | 24 | the same |
| into the room toward the save pad 40-58 frames, then back | 30 | x 280-282 (the hatch shut), RIGHT walks |
| to the pad and standing 150 frames, then B or A, then back | 36 | the same (the pad did not take him: he stopped 25-85 sub-pixels past its middle) |

Each attempt ended with LEFT and RIGHT for 30 frames each: in every one of the 186 he moved (or the shut hatch held
him on one side and the other side walked), no hatch block held him, Fusion stayed in play (sub-mode 2) and his pose
was ordinary. **Not reproduced** on the lead's image either. **Not tried:** the lead's own keys and state on arrival
(a soul equipped, the bat or a slide carried through the door, a fight), the save pad's prompt and the swap
question taken there (the pad never took him in these attempts), Main Deck's rooms.

### 3.2 Sector 1 (the first try)

Tried (spike `tools/spikes/m15-playtest-station/hatch_turn.py`, MARS demo base, soma-hatch's image: Sector 1 save room
19's left hatch into room 21, whose hatch at block x 15 closes about 11 frames after the game resumes; VERIFIED
2026-11-22, rows in `build/m15-hatch/`):

| Hero, way back | In the hatch when it shut | Then |
|---|---|---|
| Soma, RIGHT held from the room change | x 971 (inside, left of its middle) | out by the room side (x 935), walks away |
| Soma, back-dash (L) at frames 44 / 47 | 901 / never (back through before it shut) | free / in room 19 |
| Soma, slide (RIGHT, DOWN+A) at 44 / 47 | 802 / 1007 (right of its middle) | free / out by the door side, room 19 32 frames later |
| Soma, slide while turning (DOWN+RIGHT+A) at 40 / 46 | 961 / 996 | free / room 19 |
| Samus, RIGHT held; RIGHT+A at 40 / 46 | 925-929 (stopped at its face: her turn is slower) | free |
| Soma and Samus put at x 1000 while it closed | inside | out by the door side, room 19 about 33 frames later (Samus is left inside until she moves, as Fusion does) |

Neither hero was stuck: m5's rule (`soma.c`, a body's middle inside a shut block goes out by the nearer side, the
soma-hatch check) and Fusion's own both hold, and from the gap behind the shut hatch the door takes the hero back.
**Not tried:** other hatches (an arrival nearer its hatch, a hatch that locks for an event, MARS's level hatches), the
Giant Bat, Black Panther's dash, Samus's speed booster or morph ball, seed 1's own rooms. **Check**
`hatch-turn-mars-demo` keeps three of the cases (Soma walking and sliding back, Samus walking back): never lifted, never
in the shut block for more than 2 frames, free or back in room 19. VERIFIED: passes; `HATCH_TURN_MUTATE=lift`
(`SOMA_MUT_HATCH_LIFT`) fails it (soma-slide lifted from y 2495 to 2398).

## 4. Seed 1, and seeds 1-40

VERIFIED (`make rando-bundle`, then `python3 -m tools.rando patch --seed 1`; the bundle's ROM scan passed each time):

| Base | Seed 1's code | Image SHA-1 |
|---|---|---|
| 552148d (R2 batch 2, the lead's playtest) | `AOF1-Q3qLNtSprtVRMjewNFKKBQA` | 00b57066af27702ebdd73d33720ff19f41b6219e |
| 8ee230b (R2 batch 3) | `AOF1-8C6LNtSprtVRMrawSFSKBQA` | 1892b1251e8aadfa8ba03eb6444122bf6a8cfbed |
| 059ee06 (this lane's first head: every red soul with a hit a logic missile) | `AOF1-prWLNtSprtVRMkxNNlWKBQA` | 65e6bbd16d564093b20bb3977cd4f85d7aef5a7d |
| this lane on m1 5fe7640 (the lead's four answers: the Winged Skeleton in the pool, the every-side missiles) | `AOF1-4K2LNtSprtVRMko1NFaKBQA` | 6e9bacc2fddb93dda010f98b77e62d8ea820f1e5 |
| this lane on m1 694599f (five missiles, the power bombs reveal) | `AOF1-4OKLNtSprtVRMk42MFOKBQA` | c8fcb99672df7e6e59ed7d6fa0c1cde792e5602d |
| this lane on m1 12f7621 (the Giant Ghost needs Skula under water) | `AOF1-IAaLNtSprtVRSrYwSVWKBQA` | 0be488d61e9460adf4616d82d4ce3dbfc093bc5f |
| this lane on m1 e3edd46 (Soma's height on the station's edges) | `AOF1-9kGLNtSprtVRSjJPM1OKBQA` | 6cb9b3ad093e6981d592ca1812d327512fe33095 |
| the same with the undecided edges on the safe side (8.1) | `AOF1-eJuLNtSprtVRsjBPtlCKBQA` | 60cdc63bc9301382d3980114db133cf993eccadb |
| this lane on m1 183999e (batch 14, section 10; no logic change) | `AOF1-bVuLNtSprtVRMkmxMFeKBQA` | ddd46f29d2812b908ed8fc6b59dbb4a2a435ecc9 |
| this lane on m1 ef45db9 (batch 15, sections 11 and 12: the bat asks Skula in a liquid's passages) | `AOF1-QgSLNtSprtVRMjMzSVOKBQA` | 9e2a906e33d8ec8c6a01dc540d9885d8c8f9b48b |

Seeds 1-40 at each of the last seven heads (`python3 -m tools.rando generate --seed N`, then `patch --seed N`;
VERIFIED 2026-11-22, 23, 24, the height fix, batch 14 and batch 15):
each is beatable from Samus's start and from Soma's, and every location of each is held (the patcher's report: 0 not
held).

## 5. Resources

No RAM, patch site, OBJ tile, palette row or save byte taken: the code is in `reds.c`, `hero.c`, `soma.c` (the Soma
unit's ROM) and in `crossing.c` and `mode.c` (the Aria unit's ROM), called from an existing hook (the scene script's).
`m3-heroes.md` section 6 is unchanged.

## 6. The lead's answers (2026-11-22, `00-lead-directives.md` "eight answers on the playtest batch")

1. **The Buer hop in the randomizer:** "Yes" (kept, section 1).
2. **The Winged Skeleton:** "Yes": into the pool as one more red soul (2.1).
3. **Which red souls are missiles in the logic:** "Yes, logically, but all souls should break em": in play every red
   soul with a hit breaks them (2.2), the logic counts the nine that reach a block from every side (2.3).
4. **The hatch:** "Between a save and navigation room I think sector 2, Soma": tried there, not reproduced (3.1);
   then "From the navigation room into the save room, then turned around in the save room and got stuck. Fairly early
   in the seed": tried on the lead's own image at every sector, not reproduced (3.3).
5. (2026-11-23) **Five missile souls; Mandragora and Bomber Armor reveal missile blocks, never break them** (2.3).

Run at the last head: `make test-unit` and the `soma-*`, `hatch-*` and `rando-*` emulator checks (the lane's report);
the full suite is lane I's.

## 7. The Giant Ghost under water (the lead, 2026-11-24)

The lead: "Giant Ghost shouldn't work underwater in the station without Skula".

- **In play** (`combat.c`): with his lower probe in a liquid and Skula not worn, R brings no Giant Ghost out, and one
  already out goes (as R again would put it away), like the Giant Bat and Black Panther. `SOMA_MUT_GHOST_WET` restores
  the rule as before. Check `soma-fixes-1118` step `wet` (the room given water 40 px over his feet): without Skula R
  brings none out; with Skula it comes out, and it goes once Skula is off. VERIFIED: passes; mutation `ghostwet` fails
  it (it came out and stayed out).
- **In the logic** (`world.py` `_soma_water`, beside lane D's `_soma_gravity` and its rule for a room of water): where
  Fusion's database asks the Screw Attack in a room of water, Soma is asked the table's `fusion.ScrewAttack.water`
  (the Giant Ghost and Skula; `make_caps.py`); 24 such edges, 90 dry ones. Unit test
  `test_screw_attack_under_water_asks_skula` (Sector 4's edges the Ghost decides need Skula, Sector 1's do not);
  mutation `AOF_RANDO_MUTATE=screw_water_dry` fails it (VERIFIED).

## 8. Soma's height on the station (the lead's playtest, 2026-11-24)

The lead, on seed `AOF1-ZseLNjY3sDAxtDQ0MDE1tzAyNNOprtVRSjYyM1KKBQA` (seed 3708419104578216, swap anywhere, data
tag c262): "Soma can't reach Arachnus as he can't jump high enough to make it through the first half of his room" and
"And Samus can't defeat him".

**What the logic asked there** (VERIFIED by reading the world, `W.edge_req`): Main Deck room 38 (Arachnus Arena).
For Samus the fight (Arena to Event - Arachnus) asks `fusion.Missiles`, which a Missile Tank alone does not give (the
derived ammo needs `fusion.MissileData`, the launcher: `world.py` `count`); with only Bombs and a Missile Tank she was
not counted. For Soma the boss table asks nothing for Arachnus (`make_caps.py` bosses: beaten when his room is
reached), and every edge from the door down to "Next to Pickup" and up to "Arena" asked nothing of either hero
(Samus's base jump climbs them). So the seed's sphere 1 at the arena rested on Soma: the climb he cannot make.
Whether that seed is beatable as built is not checked (its placement is not in this worktree: its data tag is an
older tree's).

**The model of the room** (`tools/soma_logic.py`'s walker, INFERRED): from "Next to Pickup" (the room's bottom right)
to "Arena" (its top right) the right-hand shaft rises about twelve blocks; his base jump (four blocks up), with or
without Malphas's double jump (six), does not climb it; flight (the Giant Bat or Hippogryph) does. This agrees with
the lead's report; it is not measured in the emulator. Black Panther gives no height.

**The general fix** (`tools/rando/logic/make_heights.py`, a build-time tool; `make_caps.py` writes its result into
`capabilities.json` "height_edges"; `world.py` `_soma_height` applies it). Every edge of Fusion's database inside one
room is walked with the model from its start to its end (node places: Randovania's coordinates, pixels in the room,
read from `ref/randovania`; a door node by its door record; a point dropped to the floor below it, a point inside a
block moved to the nearest open cell within three blocks), with every soul but his height, with Malphas, with
flight, with both. Where the low kit fails: "hi" (Malphas or flight pass: the table's `fusion.Hi-Jump`) or "fly"
(only flight passes: `fusion.SpaceJump`); the model's rare "Malphas passes, flight does not" is asked as "hi". Soma's
copy of the edge is its requirement and that height. **306 edges in 128 rooms** (164 "hi", 142 "fly"); 1052 edges
the low kit passes; 77 the model does not pass even with both (left as they are) and 63 whose places it cannot set
(left as they are). Seed 1's Arachnus climb now asks Soma the Giant Bat or Hippogryph. Unit test
`test_height_he_cannot_jump_asks_his_height`; mutation `AOF_RANDO_MUTATE=height_none` fails it (VERIFIED).

## 9. Tanks, and every boss's requirement

- **Tanks fire nothing** (the lead, 2026-11-24: "missile tanks without missile launcher, and pb tanks without power
  bombs, do not let you fire the weapon"). VERIFIED by reading and by test: the converted logic already asks it (a
  tank's ammo is derived ammo whose data is required: `convert_fusion.py` "needs", `world.py` `count`); no rule in the
  logic or the fill counts a tank alone (searched `tools/rando/logic` and `tools/rando/gen` for the tanks, `ammo_of`,
  `unlocked_by`). Unit test `test_tanks_alone_fire_nothing` (Missiles and Power Bombs from tanks alone: no; from the
  data: yes; the Arachnus fight with Bombs and a Missile Tank: no); mutation `AOF_RANDO_MUTATE=tank_ammo` fails it.
- **Every Fusion boss** (spike `tools/spikes/m15-playtest-station/boss_reqs.py`): the 14 boss event edges of the
  converted graph (SA-X, Arachnus, Yakuza, Neo-Ridley, Charge Core-X, Zazabi, Nettori, B.O.X., Wide Core-X, Serris,
  Nightmare, Varia Core-X, X-B.O.X.'s Wave Core-X, X-B.O.X.) are each Randovania's own requirement, converted again by
  the converter from `ref/randovania` and compared: none differs (VERIFIED). Soma's side is the capability table's
  boss rule by design (the lead's: beaten when the room is reached, but Mega-X the charged swing and the B.O.X. pair
  the dive kick).

### 8.1 The edges the model cannot decide (the coordinating session, 2026-11-24: the safe side)

The first build left 77 edges the model did not pass even with Malphas and flight, and 63 it could not place, as
they were. Now (`make_heights.py`, `world.py` `_soma_height`):
- **44 of the 77 lie in an elevator's room** (its platform cells; the walker does not ride an elevator, Soma rides one
  as Samus does, VERIFIED by the `soma-elevator` check): left as they are. Making them Samus's only made every seed
  unbeatable from Soma's start (the generator's "cannot be beaten from soma's start even with every item", 9 unit
  tests failing: VERIFIED), as the elevators join the sectors.
- **The other 33 are Samus's only** (Soma's requirement false), by room: Main Deck/Silo Catwalk (4); Sector 2
  (TRO)/Data Courtyard (2), Nettori Arena (4), Overgrown Spire (3), Zig-Zag-Zone (1); Sector 3 (PYR)/Fiery Storage
  (3), Garbage Chute (1), Namihe's Lair (2), Westbound Glass Tube (2); Sector 4 (AQA)/Aquarium Kago Storage (2),
  Aquarium Pirate Tank (2), Broken Bridge (2), Serris Speedway (1); Sector 5 (ARC)/Data Room (2); Sector 6
  (NOC)/Entrance Lobby (2).
- **The 63 unplaced ask flight** (the Giant Bat or Hippogryph), by room: Sector 1 (SRX)/Charge Core Arena (7);
  Sector 2 (TRO)/Data Courtyard (2), Dessgeega Dorm (3), Zig-Zag-Zone (6); Sector 3 (PYR)/B.O.X. Arena (8), Fiery
  Storage (2), Garbage Chute (2), Lava Maze (2), Processing Access (2), Security Access (7); Sector 4 (AQA)/Drain
  Pipe (2), Powamp Shaft (4), Reservoir Vault (5), Serris Arena (7); Sector 6 (NOC)/Twin Caverns West (2), X-B.O.X.
  Garage (2).
Each is a model's verdict (INFERRED), for a later measurement to loosen. Totals: 164 edges ask "hi", 205 flight, 33
are Samus's only.

Seeds 1-40 against the build before 8.1 (VERIFIED, the SeedSpecs' locations compared): all 40 change, each in 423-440
of its 450 locations, as any change of the logic's data reshuffles a seed (the data version is part of the seed);
all 40 are beatable from both starts and every location of each is held.

## 10. Batch 14: Soma on the station (the lead's playtest notes of 2026-11-26)

The lead (`00-lead-directives.md`, both entries of 2026-11-26; lane PB's items): "Make Bomber Armor cost 50MP";
"Bomber Armor needs to be useable while crouched, and I still couldn't deploy Mandragora while crouched either";
"Several Core-X become grabbable at a point slightly too high in the air for Soma to reach without any height upgrades.
Make the grab point a little lower"; "I had a lot of trouble flying Soma as bat through 1-tile gaps in the Station and
would waste lots of MP"; "When Soma is hit in water in the station, he falls really slowly and doesn't regain movement
until he hits the ground. Match his 'taking damage in the water on the station' to Samus behavior instead". Base: m1
at 183999e merged onto batch 13 (4683afc). No RAM, patch site, OBJ tile, palette row or save byte taken: the code is
in `combat.c`, `boss.c` and `soma.c` (the Soma unit's ROM); `m3-heroes.md` section 6 is unchanged.

### 10.1 Bomber Armor costs 50 MP

`combat.c` `sc_red_cost`: Bomber Armor (red soul 46, byte 47) costs 50 (its record says 80), for the throw and his
menu's MP box. **Reading:** on the station only, as Mandragora's 50 is; the castle keeps Aria's 80. VERIFIED:
`soma-reds-thrower` (variant 2 thrown for 50) and `soma-mandragora` T (50 from the crouch) PASS; mutation
`SOMA_REDS_THROWER_MUTATE=bacost` (`SC_MUT_BA_COST`, the record's 80) FAILS `soma-reds-thrower` (MP 80 to 0).

### 10.2 Mandragora and Bomber Armor from a crouch

- **Aria (measured in rounds 5 and 6, `m8-soma-engine-r6.md` 2):** no red soul is thrown with the crouch flag set;
  UP+B from a crouch with room to stand stands him and throws on that frame. The station does the same (VERIFIED then:
  `soma-bdcancel`'s `crouch-throw`). Where he cannot stand (a gap one block high), round 6 throws Mandragora from the
  crouch (`sc_crouch_throw`).
- **Not reproduced: the lead's failed Mandragora.** In a real station tunnel (spike
  `tools/spikes/m15-playtest-station/crouch_gap.py`: Main Deck room 20, the tunnel on row 17 from block 12, the floor
  outside level with its floor; door warp, put on the floor before it, the slide in), each of UP+B together, UP first
  then B, and DOWN then UP+B threw Mandragora for 50 MP with him crouched throughout; DOWN+B and B alone are the
  crouched swing (VERIFIED, vanilla base, five presses each). The question for the lead: where he was and which keys.
- **Bomber Armor joins it** (`sc_crouch_throw`): thrown from the crouch in such a gap, its bomb made 14 px lower than
  standing (`CROUCH_LOW`: 8 px ahead and 12 up instead of 26; **Reading**, as Mandragora's `MD_UP_CROUCH`, so that it
  is made in the gap). VERIFIED: the spike (the tunnel above, the three ways: thrown, 50 MP, crouched throughout) and
  `soma-mandragora` T (made 7.25 px ahead and 12.75 up, 50 MP, crouched throughout) PASS, also `-mars-demo`; mutation
  `SOMA_MANDRAGORA_MUTATE=crouchba` (`SOMA_MUT_CROUCH_BA_SWING`) FAILS T (nothing thrown).

### 10.3 The Core-X grab a little lower

- **The targets** (spike `tools/spikes/m15-playtest-station/core_rest.py`, the MARS base's sprite lists and clipdata
  read; a freed Core-X goes to the place the room's target sprite writes, mf `target.c` `TargetCoreX`): the target's
  height over the first solid cell under it (the same in its column and the two beside), in pixels. VERIFIED read.

  | Room (area/room) | The room's other primary sprites (read) | Over the floor |
  |---|---|---|
  | 0/38 | the Morph Ball ability (Arachnus's core) | 96 |
  | 0/53 | the Space Jump ability | 96 |
  | 0/86 | Yakuza | 96 |
  | 1/27 | a pre-spawn sprite | 96 |
  | 2/22 | Nettori | 96 |
  | 3/25 | the boiler's control pad | 96 |
  | 2/18 | the High Jump ability (Zazabi's) | 80 |
  | 5/20 | Nightmare | 80 |
  | 6/13 | the Varia Suit ability | 80 |
  | 6/16 | B.O.X. 2 | 80 |
  | 1/40 | the Chozo statue (the Charge Core-X) | 64 |
  | 1/53 | the Screw Attack ability (Ridley's) | 64 |
  | 4/42 | Serris (its platforms beside) | 224 |
  | 0/13, 0/85 | the SA-X (the Ice Beam core: its own low rest, `m14-sox.md`) | 240 |

- **His plain jump** (VERIFIED, `soma-core-reach`): his feet rise 52 px, his box's top 80 px over his floor. A
  waiting core's box is 8 px each way (mf `beam_core_x.c`, `core_x.c`); it waits within 1.5 px of its target and bobs
  0 to 4.5 px under it (mf `sCoreXIdleYSpeed`: 0 to 18 sub-pixels, read). So the six targets at 96 px were 2.5 to 7 px
  out of a plain jump's reach (Arachnus measured, `m8-soma-bosses.md` 4); the 80 px ones were within it.
- **The rule:** while a Core-X can be absorbed (a primary sprite whose `samusCollision` is `SSC_CORE_X_ABILITY`,
  `boss.c` `boss_core_x_waiting`), his box's top reaches `CORE_REACH` (12 px) higher (`soma.c` `soma_draw_distance`),
  so Fusion's touch takes the core that much lower. **Reading:** the core is not moved (Fusion's own place, Samus's
  too); only the height at which he takes it. A plain jump now takes a core up to about 100 px over his floor.
- VERIFIED `soma-core-reach` (MARS, the Soma mode's image; the Charge Core-X freed by its eye's health set to 0, its
  waiting place written): 112 px over his feet, not absorbed (his top 80 + 12 against its bottom 103.75); 97.5 px (a
  96 px target's highest waiting place), absorbed on the jump's frame 13. Mutation
  `SOMA_BOSS_MUTATE=corereach` (`SOMA_MUT_CORE_REACH_NONE`) FAILS it (97.5 px not absorbed: his top 80 against its
  bottom 84.75, 4.75 px short). `sox-reach` and `sox-rest` PASS (the Ice Beam core flees at Fusion's near test first).
- **The suite's `soma-boss-wide` (lane I's run of batch 14): the check's premise, not a fault.** The Wide Core-X's
  target is over the boiler's control pad (Sector 3 room 25). With the grab lower he absorbs the core a frame earlier
  and 6.5 px lower in his jump (frame 18 at y 1146; before, frame 19 at 1120), lands 2 frames sooner, and the pad,
  which takes a hero standing still on it once the core is gone and the meltdown can be stopped (mf `misc_pad.c`, as it
  takes Samus), took him on frame 29 after the box, before the check pressed RIGHT on frame 30; before batch 14 it took
  him on frame 31 (VERIFIED: spike `wide_free.py`, batch 14 and the Soma sources before it, MARS). Taken, he is in
  Fusion's pad pose with the cooling unit's message up, which waits for A, as Samus's does; after it he moves (RIGHT
  36 sub-pixels). The check now waits for the pad and closes its message (`boiler_pad`) before asking him to move: PASS.
- **`soma-faults` (both bases):** its part F expected Bomber Armor's 80 MP on the station; now 50 there (the castle's
  reference measures only that MP fell, and keeps Aria's 80). PASS on both bases.

### 10.4 The bat through gaps one block high

- **Why it was hard (read in `soma.c` `bat_frame`, INFERRED from it):** the bat's body is 16 px high (`BAT_TOP` 15 px
  over its feet row) and a station gap one block high is 16 px, so it passes only with its feet on the gap's lowest
  pixel row: a window of one pixel. Its flight is 2 px a frame and slows by 0.25 px a frame when let go, so it cannot
  be put there by hand unless a floor or ceiling outside lines up with the gap's; meanwhile the upkeep runs, 1 MP every
  2 frames (Aria's, `soma-bat` measured). Its side probes (feet, middle, top) caught the mouth's corner.
- **The corner's help** (`bat_nudge`): a move across that meets a wall, where the same move up to 8 px higher or lower
  would go on, moves the bat that way at 2 px a frame (its own speed) and goes on across once lined up; the same across
  for a move up or down into a shaft one block wide. Only with neither UP nor DOWN held (across), or neither LEFT nor
  RIGHT (up and down), so a key held keeps its own way. The upkeep is Aria's, unchanged: the waste was the time stuck.
- VERIFIED `soma-bat-gap` (vanilla; the docking hall, a wall in column 18 with a hole one block high three blocks over
  the floor, no outside floor or ceiling lined up): from 5 px high and 5 px low the bat lines up (138 to 143, 148 to
  143) and goes through within 40 frames of RIGHT, 20 MP for the 40 frames; over a pit one block wide cut in the
  floor, 5 px off its middle, DOWN takes it in (its feet 207.75, the pit's bottom). Mutation
  `SOMA_BAT_GAP_MUTATE=nonudge` (`SOMA_MUT_BAT_NO_NUDGE`) FAILS all three (stopped at the wall at x 281.75, on the
  floor at 175.75). `soma-bat` and `soma-bat-mars-demo` PASS.

### 10.5 Hurt in water as Samus

- **Fusion** (mf `samus.c` `SamusGettingHurtGfx`, read): Samus gets her mid-air control back 0.2 s (12 frames) after
  the hit, on the first frame after that she is falling; there is no landing wait.
- **Built** (`soma.c`, the knockback's end): in a liquid (his lower probe, `WT.wet`) Aria's air knockback ends that
  way: from 12 frames after the hit (Fusion's invincibility timer, 50 at the hit, counts them) on the first frame he
  falls or stands; then he sinks or stands under his own control. **Readings:** with Skula too (as Samus with or
  without the Gravity Suit); a hit on the ground in water is still Aria's 27-frame flinch (not the note's case).
- VERIFIED `soma-water-hurt` (vanilla, Sector 1 room 21 and its sprite, the room given water 100 px over his feet):
  dry, the knockback lasts to frame 61 (the landing and its 28 + 6, Aria's, unchanged); wet, his probe in the water,
  it ends on frame 12 in the air, falling (0.28 px a frame), and RIGHT then moves him 7.45 px in the air. Mutation
  `SOMA_WATER_HURT_MUTATE=wetknock` (`SOMA_MUT_WET_KNOCK_ARIA`) FAILS it (in water to frame 94, on the floor).
  `soma-knock` and `soma-water` PASS.

### 10.6 The logic, and seed 1

The height model (`make_heights.py`, the walker `soma_logic.py`) depends on none of the five (read): a node in the
air (a Core-X's spot) is dropped to the floor under it, so the 96 px cores were already counted reachable from there
(the model was ahead of the game, which now matches it); the crouched throw and the hurt in water are not modelled.
**Corrected in batch 15 (12.1):** this said that flight does not pass a one-block passage in the walker; it does, as
the slide: the walker's and the table's "slide" has held the Giant Bat's form since round 5 (`GATE_SOULS`), so the
logic already counted the bat there and the corner's help made the game nearer to it. No logic change. Seed 1's code is new all the same (section 4): the data version hashes the code bundle as
well as the logic (`tools/rando/gen/data.py`), and it is part of the seed, so the code changes with any change of
`src/` (INFERRED: its placements reshuffle as at every head; not compared). Seeds 1-40 are beatable from both starts
and every location of each is held (VERIFIED, section 4).

## 11. Batch 15: Mandragora behind Sector 2's Power Bomb block (the lead, 2026-11-26)

The lead's answer (`00-lead-directives.md`, "batch 14 merged; Hammer, the swing's break, the bosses, the bat"): Mandragora
failed while crouched in "Sector 2 behind the power bomb block in the big main upper room". Base: m1 at ef45db9
merged onto d85a426.

- **The spot (VERIFIED, read from the MARS base):** Sector 2 room 0 (Randovania's "Entrance Lobby", 34 x 44 blocks),
  its one-block tunnel on row 28 from the room's right door (door 3, a tunnel door with no hatch, block x 31) to block
  28, where the tunnel's floor is the room's only Power Bomb block (28, 29), over a shaft down to the room's lower part.
  Behind the block is the tunnel: a player who comes in by door 3 must break the block (Mandragora, Bomber Armor) to go
  on down.
- **Reproduced (spike `tools/spikes/m15-playtest-station/md_s2.py`, MARS, the batch-14 image and this one):** he
  arrives crouched in the tunnel; LEFT, then DOWN+A slides him to the tunnel's end, where the wall stops him after a few
  frames, but the slide lasts its 33 frames (Aria's: nothing cancels it, `m3-heroes.md`). 17 frames after DOWN+A he
  lies against the end, looking still, in his slide (move 2): UP+B there did nothing at all (batch 14: no throw, no
  MP, the block whole). Once the slide had ended, UP+B threw Mandragora from the crouch and its blast broke the block
  (both facings, and DOWN+UP+B); DOWN+B is the crouched swing. **INFERRED:** the lead pressed UP+B while the slide still
  ran.
- **The fix (`soma.c`, the slide):** a new UP+B on the ground under a one-block ceiling with Mandragora or Bomber Armor
  equipped (`combat.c` `sc_crouch_soul`) ends the slide (crouched, still) and is the crouch's UP+B: the soul thrown from
  the crouch, or the crouched swing where it is refused. Any other soul, and any slide in the open, goes on as Aria's.
- VERIFIED `soma-mandragora-s2-mars`: O, a slide in the tube room (the open) with UP+B on its 4th frame: nothing thrown,
  the slide goes on; S, the lead's spot: lying at the tunnel's end in his slide (x 1818, move 2 for 3 frames), UP+B
  throws Mandragora for 50 MP, he stays crouched, and its Power Bomb explosion breaks the block (0x57 to 0). Mutation
  `SOMA_MANDRAGORA_S2_MUTATE=slidegap` (`SOMA_MUT_SLIDE_GAP_THROW_NONE`, as batch 14) FAILS S (nothing thrown, the
  block whole).

## 12. Batch 15: the Giant Bat in one-block passages (the lead, 2026-11-26)

The lead: "Logic should count bat, but enlarging the passages or shrinking the bat in those cases would help"; the
coordinating session's **Reading** (recorded there): shrink the bat's body in one-block passages, no room edit.

### 12.1 The logic already counted the bat; the liquids did not

- **Read:** the walker's and the capability table's "slide" (`soma_logic.py` `GATE_SOULS`, `make_caps.py`
  `"fusion.MorphBall"`) has been "Skeleton Blaze, the Giant Bat's form" since round 5: Randovania's Morph Ball
  passages were already the bat's in the logic. (Section 10.6 said otherwise; corrected there.)
- **What it missed:** the bat flies in a liquid only with Skula (`combat.c` guard_step refuses it, `soma.c` ends a
  flight that enters one; round 6). 16 rooms have a one-block passage in their liquid (`soma_logic.py`
  `room_liquids`, the room entry's effect and line read from the MARS base; `passages`; `wet_passage_rooms`): 1/17,
  1/29, 3/12, 4/3, 4/6, 4/14, 4/19, 4/23, 4/25, 4/33, 4/34, 4/36, 4/38, 4/40, 4/41, 5/45 (36 of the 217 passages).
- **The logic now:** where Fusion's database asks the Morph Ball in one of those rooms (`capabilities.json`
  `morph_wet_rooms`, made by `make_caps.py`), Soma is asked `"fusion.MorphBall.wet"`: Skeleton Blaze, or the Giant Bat
  with Skula (`world.py` `_soma_morph`, the edge's start room; the safe side for a room's dry passages). Unit test
  `test_morph_ball_in_a_wet_passage_asks_skula_for_the_bat` (a wet room's Morph Ball edge is not the bat's without
  Skula; a dry room's asks Skula of the bat no more than of the slide); mutation `AOF_RANDO_MUTATE=morph_wet_dry` FAILS
  it. The height model (`make_heights.py`) is unchanged: its kits hold every soul.

### 12.2 The bat shrinks in a one-block passage

- **Built (`soma.c` `bat_passage`, `bat_small_hits`):** a move the bat's own body (16 x 12 px) cannot make goes on with
  a small body, 10 x 10 px about the same middle, when the block its leading side moves into is a one-block passage
  (open, solid above and below, or left and right); the bat is then drawn toward the passage's line (its feet on the
  passage's lowest row, or its middle on the shaft's), 2 px a frame, so its own body fits again in a few frames. It
  enters a passage with its middle within 3 px of the passage's even with UP or DOWN held (the corner's help of 10.4
  takes 8 px with no such key). Elsewhere its body is Aria's. No RAM, patch site or tile.
- VERIFIED `soma-bat-passage-mars`: D, the docking hall's wall with a hole one block high three blocks over the floor
  (as `soma-bat-gap`), the bat against the face 9 px high, RIGHT+DOWN held: its feet go 134, 136, ..., 142, then the
  small body takes the hole and it lines up (143.75) and goes through. Mutation `SOMA_BAT_PASSAGE_MUTATE=noshrink`
  (`SOMA_MUT_BAT_NO_SHRINK`) FAILS D: its feet step from 142 to 144 over its own body's one-pixel window and it falls to
  the floor. L: below.
- **Every passage (VERIFIED, spike `tools/spikes/m15-playtest-station/bat_passages.py`, MARS):** the 217 one-block
  passages the walker reaches only low (99 rooms; runs of open cells walled by solid clipdata, a door's cells left out)
  each flown end to end both ways by the bat put at one end in the passage's line: all 217 pass, both ways. Held for the
  survey: Skula equipped (as the logic asks in a liquid), Galamoth (as it asks in a cold room: Sector 5's knockback cold
  pushes, which ends a flight, and Galamoth stops it, `life.c`), Fusion's invincibility timer kept up (an enemy's hit
  ends a flight: not the passage's doing; Sector 4 room 46's enemy did), the room's tanks cleared (a touched tank's
  message stops the game) and its Powamps removed (the walker's walls until killed). The survey flies the passages,
  not their mouths; the mouths are D's and `soma-bat-gap`'s.
- **MP through the longest:** the longest passage, Sector 3 room 12's row 40 (19 blocks, in its lava: the bat needs
  Skula there), took 143 frames and 72 MP end to end; the longest dry one, Sector 3 room 19's row 8 (18 blocks), 135
  frames and 68 MP, and in `soma-bat-passage-mars` L, from its mouth to its far end, 142 frames and 71 MP. The cost is
  Aria's upkeep, 1 MP every 2 frames at 2 px a frame: 4 MP a block (VERIFIED). **Not decided:** a Soma with less MP
  than a passage asks changes back in it, crouched; with the Giant Bat owned he has no free slide out (`passage_stuck`),
  so he waits for his MP to come back and flies on. The logic does not count MP.

### 12.3 Seed 1

Seed 1 (section 4): `AOF1-QgSLNtSprtVRMjMzSVOKBQA`, image SHA-1 9e2a906e33d8ec8c6a01dc540d9885d8c8f9b48b (VERIFIED, `make
rando-bundle`, then `patch --seed 1`). Its code changes as at every head (the data version hashes the logic's table,
now with the wet rooms, and the code bundle). Seeds 1-40 are beatable from both starts and every location of each is
held (VERIFIED).
