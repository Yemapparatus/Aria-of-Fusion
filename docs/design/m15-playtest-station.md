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
untouched and holds in every image. **Reading:** the Buer hop belongs with them (the same switch; it is Soma's answer to
the bomb jump into a lidded one-block hole, which the logic's `Can Use Bombs` with the slide stands for); a question
for the lead below.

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
- `src/aria/crossing.c`: a start elsewhere no longer gives the soul; `aria_opening_soul_drop()` takes soul 0 and its
  wearing away again. It runs after each step of the opening's script (script 3, `mode.c`'s scene hook, `AOF_WAY_BACK`,
  which every randomizer image has) and at every door (`aria_exit_target`, for one-pool images without the way back).
  Soul 0 is never a seed's item (`tools/rando/gen/data/pool.json` lists red souls 1-54), so nothing earned is taken.
  **Reading:** the Winged Skeleton is then not in the game at all; a question below.
- `tools/rando/patch/drops.py`: the first record has no red soul.
- `tools/soma_logic.py`: a Missile Geron needs a red soul owned (it was always his). The playtest mode's walk keeps the
  opening's soul in its start (`before`), as that mode's new game does.

**Checks.** `soma-own-moves` step `start`: after the opening his block owns no red soul and wears none (VERIFIED;
mutation `opening`, `ARIA_MUT_OPENING_SOUL`, fails it). Unit tests `test_soma_no_red_soul_from_new` (VERIFIED: fails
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

**The logic.** `soma_logic.py` `GATE_SOULS["missile"]` is every red soul with a hit (`RED_SOULS`: 51, not the four in
`NO_HIT_SOULS`), was the Slime alone; `kit["geron_missile"]` the same set. `make_caps.py`: `fusion.Missiles`,
`fusion.MissileData`, `fusion.DiffusionMissileData`, `fusion.tpl.Can Kill Geron` and `fusion.tpl.Can Kill Stabilizer
Geron` from that set; `capabilities.json` regenerated. **Reading:** a red soul counts from any side, as the Slime did
(the logic has no geometry for Fusion's requirements); some souls reach only one side (the Ukoback's flame stays 8 px
before him; Needles' ball 20 px before him; a soul thrown in an arc passes over a low block), a question below.
`python3 tools/soma_logic.py check` still passes on `seeds/soma-pickups.json` (VERIFIED).

**Checks** `soma-reds-missile-a` (bytes 1-28) and `-b` (29-55), vanilla base, about 30 s each with both in parallel:
each red soul in a ring of blocks one free cell around him (and Needles, the Ukoback and the Giant Skeleton also at
the two-block wall right before him): every soul with a hit breaks one within 240 frames, the Giant Skeleton breaks
the wall, the four without a hit break none. VERIFIED: both pass; mutation `point` (`REDS_MUT_BOX_POINT`) fails both
(8 souls in -a, 10 and the Giant Skeleton's wall in -b; `build/mut-reds-point`). `soma-reds-thrower` still passes with
`BOX_OWN_RULE` (it failed on the dish's 41-frame delay and the boulder's landing before that rule; VERIFIED).

## 3. The hatch: not reproduced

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

## 4. Seed 1

VERIFIED (`make rando-bundle`, then `python3 -m tools.rando patch --seed 1`; the bundle's ROM scan passed each time):

| Base | Seed 1's code | Image SHA-1 |
|---|---|---|
| 552148d (R2 batch 2, the lead's playtest) | `AOF1-Q3qLNtSprtVRMjewNFKKBQA` | 00b57066af27702ebdd73d33720ff19f41b6219e |
| 8ee230b (R2 batch 3) | `AOF1-8C6LNtSprtVRMrawSFSKBQA` | 1892b1251e8aadfa8ba03eb6444122bf6a8cfbed |
| this lane (the logic's missiles and Gerons, the regenerated capability table) | `AOF1-prWLNtSprtVRMkxNNlWKBQA` | 65e6bbd16d564093b20bb3977cd4f85d7aef5a7d |

Every location of the seed is held (the patcher's report).

## 5. Resources

No RAM, patch site, OBJ tile, palette row or save byte taken: the code is in `reds.c`, `hero.c`, `soma.c` (the Soma
unit's ROM) and in `crossing.c` and `mode.c` (the Aria unit's ROM), called from existing hooks (the scene script's,
the door loader's). `m3-heroes.md` section 6 is unchanged.

## 6. Questions for the lead, and the run

1. **The Buer hop in the randomizer** (section 1): it came with the slide's switch. Keep it (as in the playtest mode)?
2. **The Winged Skeleton** (2.1): it is no longer anyone's from New and the pool never held it, so no seed gives it.
   Leave it out, or add it to the pool as one more red soul?
3. **Which red souls are missiles in the logic** (2.2): all 51 with a hit from any side (built), or only those that
   reach a block on every side?
4. **The hatch** (3): which room, and which hero? A save from before the door, or the seed's code and the room's name,
   would let it be reproduced.

The suite at the lane's head (`make test JOBS=10`) is in the lane's report.
