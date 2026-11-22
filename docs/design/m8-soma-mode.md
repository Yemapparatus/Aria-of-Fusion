# M8: a playtest mode for Soma on the station (plan, 2026-11-17)

The lead's request and answers are in `00-lead-directives.md` (2026-11-17, "the Samus mode is done for now; next, the
Soma mode" and the answers under it). This is the plan and the placement rules for the lead to approve, the mirror of
`m7-samus-mode.md`. **Approved by the lead as proposed (2026-11-17)**; the decisions of section 9 stand as written
there. Nothing of the mode is built yet. Claims are tagged as in every design document.

Revised the same day after the lead's corrections: no max-up items (Aria raises maxima by levels; station enemies give
experience instead), Soma's water rule, the free back-dash, Buer for bomb blocks; and the raised one-block holes
discussed (4.1). Then, after the approval: every soul must work on the station, and the extra canisters give him every
soul (3.2, 5).

## 1. The journey

The Samus mode already has every piece; the Soma mode walks it the other way.

- **The start: the castle's start, with Mina and Arikado.** New as SOMA starts in 00-00 through the arrival the Samus
  mode's departure uses (`aria:castle-start-00-00`, which leaves Aria's opening unseen), so Aria plays its own
  opening: the mosaic, Soma's line with Arikado, Mina beside them. Today New as SOMA in the playtest image starts
  through the demo's 00-00 arrival, at the room's door with no opening (`Makefile` `SAMUS_MODE_ARGS`; `opening` 0 in
  `crossings/aria.json`, where the castle's start has 1; VERIFIED read). One build argument; then measured.
- **To the station: Mina's (or Arikado's) "Return to the station?"** It is asked of whichever hero is in play
  (`src/aria/mode.c` never looks at the hero) and was measured with Soma before the Fusion side's release repair:
  question, No, Yes, and he arrived in the docking bay with his own HUD (`m7-samus-mode.md` 8.1, VERIFIED then). His
  first trip is Fusion's new game, so the gunship's release runs (`m7-samus-mode.md` 8.4): the ship's beam lowers the
  hero through Samus's pose code (`SPOSE_ON_SAVE_PAD`). With Soma that has not been looked at since the repair.
  **Wording:** "Return to the station?" reads oddly on his first trip; "Go to the station?" for a hero who has never
  been there is one more string (a decision, 9).
- **Back to the castle: the ship.** Boarding (the gunship's lock and pull-up, which run on Samus's code as Fusion's
  pads do for him), the ship-leaving shots and the castle's start, where Arikado alone offers the next trip. Never run
  with Soma. ASSUMED to need repairs of the same kind as the pads needed.
- **One image** (the lead: "One image is fine, this is just for testing"): `make samus-mode` builds both modes. New as
  SAMUS is the Samus mode, New as SOMA the Soma mode. The castle's room pickups are Fusion items only while Samus is
  the hero; with Soma in play they are Aria's own (`m7-samus-pickups.md` 4, VERIFIED). The station mirrors it: its
  item spots give Soma's things while he is the hero and Samus's own items while she is. Either hero taking a spot
  clears it for both (Fusion's own collected flag).

## 2. The station's item spots

Read from MARS's location list (`ref/mars-patcher-py/src/mars_patcher/mf/data/locations.json`, VERIFIED read; the
image's Fusion base is the bare MARS base, whose items are vanilla Fusion's):

- **24 major spots**: the 17 abilities (data rooms and bosses' Core-X), 4 security levels (events, not items: they
  stay as they are), and 3 event spots (the Boiler, the animals, the auxiliary power) where MARS places Infant
  Metroids in a seed.
- **103 minor spots**: 20 Energy Tanks, 49 Missile Tanks, 32 Power Bomb Tanks, 2 MARS metroid spots. By area: Main
  Deck 15, Sector 1 13, Sector 2 17, Sector 3 16, Sector 4 15, Sector 5 15, Sector 6 12.

What feeds them (the lead: "weapons, armor, accessories, ability soul canisters, healing items, etc. Roughly arranged
for vanilla power creep and enough movement to allow progression"): **the castle's own room pickups, in vanilla
Aria's order.** There are 115 (`tools/spikes/samus-mode/pickups.py`, VERIFIED): money 18, consumables 36, weapons 28,
armour and accessories 23, soul canisters 10; by area Corridor 20, Chapel 12, Study 11, Dance Hall 8, Inner Quarters 8,
Floating Garden 6, Clock Tower 5, Reservoir 24, Arena 7, Top Floor 9, Forbidden Area 2, Chaotic Realm 3. Dealt in that
order onto the station's spots in the order Soma first reaches them, that is vanilla Aria's power curve on the
station. His maximum HP and MP grow by levels, from the experience station enemies give (5).

## 3. The placement rules

### 3.1 The 17 ability spots: his souls

In vanilla Fusion's order (the order of MARS's list). The castle's movement souls and the lead's gate souls take the
spots of the Samus upgrades that do the same job; the Charge, Wide and Plasma Beams' spots, her damage steps, are his
weapon steps.

| Fusion spot (room) | Samus got | Soma gets | Why |
|---|---|---|---|
| Main Deck data room (0/39) | Missiles | **Slime** (red) | missile blocks (the lead) |
| Arachnus (0/38) | Morph Ball | **Skeleton Blaze** (slide) | one-block passages, as the Morph Ball's |
| Charge Core-X (1/40) | Charge Beam | a weapon | his first step up, as the Charge Beam is hers |
| Sector 2 data room (2/8) | Bombs | **Buer** (blue) | bomb blocks (the lead) |
| Zazabi (2/18) | Hi-Jump | **Malphas** (double jump) | higher ledges, as in the Samus mode |
| Serris (4/42) | Speed Booster | **Black Panther** (blue) | Speed Booster blocks (the lead) |
| Sector 3 data room (3/21) | Super Missiles | **Flying Armor** (blue, float) | gaps |
| Mega-X (6/13) | Varia Suit | **Galamoth** | heat and cold; lava and acid in part (the Varia Suit's rates, the lead) |
| Sector 5 data room 1 (5/5) | Ice Missiles | **Undine** (yellow), and since 2026-11-19 **Catoblepas** (blue) and **Cockatrice** (red) | walking on water; Fusion's freeze (61) |
| Wide Core-X (3/25) | Wide Beam | a weapon, and since 2026-11-19 **Mandragora** (red) | a later step; Power Bomb blocks (62) |
| Sector 5 data room 2 (5/5) | Power Bombs | nothing since 2026-11-19 (was **Mandragora**): MARS never gives it (62) | |
| Yakuza (0/86) | Space Jump | **Hippogryph** (high jump) | any height, as in the Samus mode |
| Nettori (2/22) | Plasma Beam | a weapon | a later step |
| Nightmare (5/20) | Gravity Suit | **Skula** (yellow) | water no longer slows him; with Galamoth, lava and most acid (the lead) |
| Sector 4 data room (4/4) | Diffusion Missiles | a canister of several souls (3.2) | free: the back-dash is given |
| Wave Core-X (6/16) | Wave Beam | **Giant Bat** (blue, flight) | late, as flight should be |
| Ridley (1/27) | Screw Attack | **Giant Ghost** (blue) | Screw Attack blocks (the lead) |

Thirteen souls (Slime, Skeleton Blaze, Buer, Malphas, Black Panther, Flying Armor, Galamoth, Undine, Mandragora,
Hippogryph, Skula, Giant Bat, Giant Ghost), each of which must work on the station (5). Soul categories from
diamondsoul's enum table (`docs/re/qol-blobs/enums.json`, VERIFIED): red Slime and Mandragora; blue Buer, Black
Panther, Flying Armor, Giant Bat and Giant Ghost (one blue at a time, so five of them compete for one place); yellow
Undine and Skula; Skeleton Blaze, Malphas, Hippogryph and Galamoth are ability souls, on once owned. The weapon
spots take weapons of the castle's list at that point of its order.

**His moves in the mode** (the lead: "Free back dash, no free slide"): the back-dash every visitor is given stays
given; the slide comes from his record only, with Skeleton Blaze, so it means to him what the Morph Ball means to
Samus. One exception (the lead, 2026-11-22, `m14-crossings.md` 8.8): when a crossing leaves him crouched in a one-block
passage without Skeleton Blaze or the Giant Bat, DOWN+A slides him on until he is out of it, and nowhere else.

### 3.2 The 103 minor spots and the three event spots

- **Energy Tank spots (20): healing items** (the lead: "healing items to match energy tanks"): the castle's potions
  and food, in vanilla order.
- **The other 86 (49 Missile Tank, 32 Power Bomb Tank, 2 metroid and 3 event spots):** the castle's weapons (25,
  the three of 3.1 apart) and armour and accessories (23), in vanilla order; its remaining consumables (16); and **soul
  canisters** in the rest (22). Money stays out, since nothing on the station sells.
- **Every soul** (the lead: "We need to get every soul working on the station ... they may as well either be random
  or multiple so Soma ends up with all of them"): those 22 and the Sector 4 data room's spot are 23 canisters of
  several souls each, which together give him every soul nothing else does. Aria has 120 (55 red, 24 blue, 35 yellow,
  6 ability; `seeds/soma-demo-100.json`, from DSVEdit's ranges); 3.1 gives 13 and a new Soma has the Winged Skeleton
  (`m4-soma-combat.md` 3.1, VERIFIED), so 106 are left: four or five a canister. They are dealt in vanilla order (the
  castle area where each soul's enemy is first met; the Gravekeeper and Kicker Skeleton souls by their own castle
  places), so an early canister holds early souls. Random is the randomizer's, later. A canister of several souls
  shows one box naming them (to be designed with the pickups).
- **Order:** each spot's rank is the step of 3.1 after which Soma can first reach it; the castle's items are dealt by
  rank. A generator (`tools/soma_pickups.py`, the mirror of `tools/samus_pickups.py`) computes the ranks from the
  station's door graph (`build/hero-gates/fusion_door_graph.json`, `port-hero-gates.md` 6) with the gates of 4 in
  place of Samus's abilities, writes the seed file and prints the whole table for approval before anything is built.

## 4. The gates (the lead's mapping)

Counts from `port-hero-gates.md` 2 (VERIFIED by its script).

| Gate | Rooms | Soma passes it with | How (proposed) |
|---|---|---|---|
| Missile blocks | 11 | Slime (red) | his Slime shot breaks a missile block it touches, as a missile does |
| Bomb blocks and chains | 41 and 22 | Buer (blue) | a fire wheel breaks a bomb block it touches, as a bomb's blast does. Measured in Aria (00-14, Buer equipped and switched on with R): two wheels circle him, their middles from 48 px above his feet to **8 px below them** and 28 px to either side, MP 80 to 76 in 60 frames; so they reach a block he stands on and blocks beside him (VERIFIED). The Bat's ring, measured first, grows to about 25 px around his middle in 13 frames and is gone by 18, its lowest pixel 1 px above his feet: it cannot reach below him (VERIFIED), which is why the lead chose Buer |
| Power Bomb blocks | 20 | Mandragora (red) | its scream breaks every Power Bomb block on screen, as a power bomb's blast; and the bomb blocks too, as a power bomb does (a decision, 9) |
| Power Bomb blocks (2026-11-19) | 20 | Bomber Armor (red), besides Mandragora | the lead (`00-lead-directives.md`, "round 4's lane questions", d14ef30): "it's box, but also any power bomb blocks on screen. Logic change included." Its blast breaks every Power Bomb block on the screen (only those, not bomb blocks: `m8-soma-souls.md` 7.10); either soul opens the gate |
| Wave gates approached from the far side (2026-11-19) | every gate of the station (a switch on one side of it) | his logical Wave Beam: Altair, Arachne, Axe Armor, Beam Skeleton, Demon Lord, Legion, Lightning Doll, Nightmare, Siren, Tiny Devil, Valkyrie, Creaking Skull | the lead (`00-lead-directives.md`, "the souls that are his logical Wave Beam; any soul hits a wave gate", b380b82). In play any soul hits a switch from either side and no weapon through the gate (`m8-soma-souls.md` 7.4); in the logic only these twelve open a gate from its far side, and wherever the seed asks for the Wave Beam. **Reading:** a listed soul counts once it is built on the station (Axe Armor and Siren today) |
| Screw Attack blocks | 33 (9 of the 14 tube ends) | Giant Ghost (blue) | while the ghost is out, his body breaks a Screw Attack block it touches, as her Screw Attack does by contact (or the ghost's body: a decision, 9) |
| Speed Booster blocks | 34 | Black Panther (blue) | his body breaks one while he dashes, as hers does while she boosts. The shafts only a shinespark climbs need flight or Hippogryph (the generator's order takes care of it) |
| Speed Booster blocks struck from straight below (2026-11-19) | 26 (of the 34; 234 of 381 blocks: INFERRED, `m8-soma-pickups.md` 26) | Hippogryph (ability) | the lead, 2026-11-19: "have Hippogryph break those shinespark blocks and add that to the logic"; Black Panther keeps the horizontal ones (20 rooms). The move is lane E's; which room needs which: `tools/spikes/hero-gates/speed_below.py` |
| One-block passages | about 115 rooms | Skeleton Blaze | the slide (VERIFIED on the station for passages at floor level, `m3-soma-in-fusion.md` 4); the holes that start above the floor: 4.1 |
| Ladders | 57 | climbing (the lead) | Samus's ladder movement for his body: grab on contact, up and down a wall ladder, along a ceiling one, let go with A or DOWN. **He has no climbing frames in Aria:** a borrowed pose or new art (a decision, 9) |
| Water | 37 | Skula; Undine | the lead's rule: by default he sinks and moves as Aria moves him under water with Skula (to measure in Aria first); with Skula equipped water does not affect him, as the Gravity Suit frees Samus; Undine lets him walk on the surface, as in Aria (one yellow at a time) |
| Heat, cold | Sector 3's heated rooms (8, with lava); cold 13 (Main Deck 1, Sector 5 12) | Galamoth | immune |
| Lava, acid | Sector 1 lava 2, acid 4; Sector 3's 8 | Galamoth; Galamoth and Skula | Fusion's rates, confirmed by the lead: none: acid every frame, lava every 3rd; Galamoth: lava every 5th, acid every 2nd; both: lava none, acid every 4th. His own figure per hurting frame |
| Shot blocks | 81 | any hit | his swing must count as a beam hit (`feasibility-soma-in-fusion.md`: melee as Fusion's beam-and-bomb weakness); to verify |
| Hatches | all | any hit, when unlocked | security levels are events and stay as they are |

### 4.1 One-block holes that start above the floor (the lead's concern)

Samus reaches them by morphing in the air at the top of a jump and rolling in (Fusion lets her morph in mid-air), or
by hanging from the hole's lip and pulling herself in (Fusion has a pose for it). Soma's slide starts only on the
ground. Ideas:

- **A. A mid-air slide** (recommended): with Skeleton Blaze, DOWN+A in the air puts him into the slide's 16 px body
  and its forward speed, so at the top of a jump he slides into a hole at that height. It is Samus's mid-air morph
  with Aria's own slide frames: no new art, the same soul as the slide, and a tunnel he can see he can try.
- **B. The pull-in from a hang**, Fusion's other way: he grabs a hole's lip and pulls into the slide. Faithful to the
  station, but he has no ledge grab and no hanging frames in Aria (art, as for ladders).
- **C. Giant Bat's form**: in Aria the bat fits through small gaps (the randomizers treat the bat as the slide's
  substitute, `docs/research/08-content-and-mechanics.md`). Faithful to Aria, but late (the Wave Core-X's spot), so it
  cannot be the only way.
- **D. Room edits**: a step or a block under a hole (data only; the lead approved edits where necessary). The fewest
  new mechanics and the most edits.

**First, count them:** from the station's clipdata (the gates script), every one-block passage whose mouth is above
the floor he stands on beside it, how high, and whether a ceiling over the mouth stops a jump to it; the same for
one-block-wide vertical shafts, which Samus climbs by bomb-jumping and Soma must climb standing (his body's width
against 16 px, not measured). Proposed: A, with D for any hole A cannot reach, decided on the count.

## 5. His kit and his growth on the station

- **His menu.** Five of the placed souls are blue and two red, one of each equipped at a time, so he swaps souls all
  the time: a Soma page in MARS's own menu (the decision of 2026-11-13: the station keeps MARS's menu and gets a Soma
  page beside it) with his soul set, his equipment and his items. The first piece after the journey.
- **Every soul must work on the station** (the lead, 2026-11-13 and again 2026-11-17). Built today: the back-dash,
  slide, double jump and Hippogryph (from his record) and the Winged Skeleton's spear (`m3-heroes.md` 5, VERIFIED
  then). First the gate souls (Slime, Buer, Mandragora, Giant Ghost, Black Panther, Flying Armor, Giant Bat, Skula,
  Undine, Galamoth), then the rest in the canisters' order, so that whatever slice the lead plays gives only souls
  already built. Before the rest is sized, a survey by kind: many yellow souls only change his stats or resistances,
  many red souls are a projectile of one shape, and the blue ones are companions with their own behaviour.
- **Experience** (the lead: "Add experience to killing station enemies"): a station enemy he kills gives experience,
  and his levels raise his maximum HP, MP and his stats by Aria's own rule (his record holds his experience and level;
  Aria's level table is in the ROM). Proposed: a Fusion enemy's experience from its own health in Fusion's stat table,
  times a factor set so that a sector cleared gives about what the castle area of the same rank gives a vanilla Soma;
  Aria's LEVEL UP shown on the station. A figure for the lead to tune after a first play.
- **Weapons.** Every weapon is drawn with the Knife's graphics (`m4-soma-combat.md` 7); the castle's 28 weapons need
  their own graphics and swing classes before they can be placed. **Drawn and swung since round 2: section 51 and
  `m8-soma-weapons.md`** (Valmanway's whip rule and the Handgun's shot pictures are left).
- **Items.** Potions and the other consumables used from his menu; armour and accessories counted in the damage he
  takes (his provisional rule, `m4-soma-life.md` 4).

## 6. Faults carried over from the lead's earlier reports

- Hippogryph does not stop at ceilings and gets no refresh in mid-air (2026-11-13). **Repaired: section 42.**
- The elevator's floor panel is not drawn during the ride (2026-11-12). **Repaired: section 43.**
- No damage numbers on station enemies he hits (2026-11-12). **Built: section 46.**
- UP+B with no red soul swings his weapon (the lead's rule of 2026-11-12): not established whether it was built.
  **It was not; built: section 45.**
- Navigation pads seize either hero; on the vanilla base Adam's briefing never ended with Soma (`m4-survey-station.md`
  1, VERIFIED then); not tried on MARS.
- Found by lane P's walk of round 2 (`m8-soma-pickups.md` 13.3, VERIFIED there by the walker), lane E's to answer:
  the Missile Gerons cost him 7 spears and about 12 s of waiting for MP among enemies (he died once); Sector 1 room
  4's hatch stays shut (its parasite is immune to his swing) and room 14's gate (sprite 0x16) is not opened by his
  swing or spear from the east; Sector 2 room 0's shot block at his feet (0x53) is missed by every attack he has
  (swing, crouch swing, spear); at level 1 Sector 2's enemies nearly kill him (room 3 took 316 of 320 HP, room 23
  killed him). Since then lane E's E7 changed his attack and defence (section 47) and lane W his swing (section 51):
  the `soma-walk` check (the ship to the data room) passes on the merged image, but the spike's legs past those blocks
  were not re-run there (round 2's integration, section 51).
- **Round 3 (2026-11-18, section 53):** lane E re-measured those blockers against the present figures
  (`m8-soma-engine-r3.md` 9): the Gerons are settled by E10 (three spears of 10 kill a Missile Geron for 34 MP, no
  wait); room 4's parasite is immune to the plain beam by Fusion's own stats, Samus's too; room 14's gate switch cannot
  be reached from the far side by anyone (a route matter, lane P); the shot block at his feet in 2/0 waits for the
  lead's swing-reach decision or a room edit; Sector 2's Zoros still take 316 of 320 HP (the provisional damage rule).
  Lane P's walk of round 3 (`m8-soma-pickups.md` 17) found the Gadora at Arachnus's door (0/10): five spears counted
  nothing there and he died; past Arachnus the lidded mouths of section 16 are now on the slice's way (0/14, 2/0).

## 7. Bosses and the story

Eleven of the 17 ability spots are bosses' (Arachnus, the Charge Core-X, Zazabi, Serris, Mega-X, the Wide Core-X,
Yakuza, Nettori, Nightmare, the Wave Core-X, Ridley), so they are on the path, not an extra. No boss has been fought
as Soma. Fusion's bosses take damage by weakness flags; the starting rule is the feasibility study's mapping (his
melee as beam and bombs, heavy swings as a charged beam, red souls as missiles). The ability a Core-X gives goes to
Samus's equipment today; in the mode it gives the spot's soul. The data rooms' download runs on Samus's pad code; not
run with Soma. The SA-X's encounters, the Box fights and the ending are a later step (proposed: every area reachable
and every item boss beaten first; a decision, 9).

**Round 3 (2026-11-18, section 53):** Serris, Mega-X and the Wide Core-X were fought and won as Soma, each Core-X
giving the seed's thing (`m8-soma-bosses.md` 8). Mega-X is hurt only by a charged beam, so only a heavy weapon's swing
hurts it; the Charge Core-X gives a sword: a question for the lead (8.3).

**Round 4 (2026-11-19, lane B, `m8-soma-bosses.md` 9):** Yakuza and Nettori fought and won as Soma, each on boss.c's
list and measured against Samus's own fight (her missile 10, stun timer 16 after); his weapon at a Core-X's shell sends
out an X as her beam does; the lead's "Require a heavy weapon before Mega X" is a rule of `tools/soma_logic.py`, met by
the placement (the Broadsword at Sector 2 room 9, among six rows), with `soma-boss-megax` taking it at its spot; any
weapon still hurts Mega-X (the lead: "Keep both"). Yakuza's grab holds him and Samus's wiggle frees him (the lead:
"Hold, wiggle free"; 9.10): LEFT and RIGHT pressed in turn, her numbers. Nightmare, the Wave Core-X and Ridley are next
(9.8).

## 8. The pieces, once the plan is approved

| Piece | What | Estimate |
|---|---|---|
| Journey | his start at the castle's start, the trip to the docking bay (the gunship's release with him), the ship back, the question's text; `soma-mode` check | 1 aw |
| His moves | the slide from his record only, the back-dash given | 0.25 aw |
| His menu | a Soma page in MARS's menu: souls, equipment, items | 2 aw |
| Pickups | `tools/soma_pickups.py` (generator and table), the seed, the station's tanks, data pads and Core-X giving his things while he is the hero, with Aria's item icons and message | 2 aw |
| Experience | station kills give experience; Aria's levels on the station | 1 aw |
| Weapons | the castle's 28 weapons drawn and swung on the station | 1 to 1.5 aw |
| Gate souls | the ten souls of 5 and their block breaking (4) | 3 aw |
| Every other soul | about 105 souls on the station, in the canisters' order; a survey by kind first | not sized: likely the largest piece (8 aw or more, ASSUMED); **lane O's survey of round 2: about 19 aw (ASSUMED estimates, `m8-soma-souls.md` 2)** |
| Water, hazards, ladders, raised holes | the lead's water rule, Fusion's rates, climbing, 4.1 | 2 aw (ladder art apart) |
| Faults of 6 | | 1.5 aw |
| Bosses | the eleven item bosses as Soma, then the SA-X and the rest | 2 to 4 aw (not sized: nothing measured) |
| Balance | his damage and the damage he takes, after a first play | 0.5 aw and the lead's tuning |

About 16 to 19 aw for everything but the other souls, which may double it. **Proposed first slice for the lead to play:** the journey, his
moves, his menu, the pickups, experience, and the Main Deck and Sectors 1 and 2 as far as Zazabi (Slime, Skeleton
Blaze, Buer, Malphas, the mid-air slide; the bosses Arachnus, the Charge Core-X and Zazabi), as the Samus mode was
played in stages.

## 9. Decisions for the lead

1. The ability spots' table (3.1).
2. The minor spots (3.2): healing items at the 20 Energy Tank spots, then gear, the remaining consumables and 22
   soul canisters; with the Sector 4 data room's, 23 canisters of several souls that give him every soul (the lead,
   after the approval).
3. The raised holes (4.1): the mid-air slide, with room edits for what it cannot reach, after the count.
4. Giant Ghost: his body breaks Screw Attack blocks while the ghost is out, or the ghost's body.
5. Mandragora breaks bomb blocks as well as Power Bomb blocks (as a power bomb does), or only its own.
6. Ladders: a borrowed pose of his, or new art.
7. The question's text on his first trip ("Go to the station?").
8. Experience: from each Fusion enemy's health, scaled to vanilla Aria's curve.
9. The scope: every area and every item boss first; the SA-X, the Box fights and the ending later.

## 10. Built: the journey (2026-11-17)

The first piece of the first slice. VERIFIED unless marked; spike `tools/spikes/soma-mode/trip.py` (the trip frame by
frame with pictures, `BOARD=1` through the boarding), check `soma-mode`.

- **His start** is the castle's start (`layout.json` `samus_mode.start_arrival_soma`, `aria:castle-start-00-00`;
  the Makefile and the `samus-mode` check take it from there). New as SOMA: 00-00 at x 168, where vanilla's new game
  puts its hero after the prologue, Aria's opening holds him on its first frame, A through it, START frees him.
- **To the station: nothing to repair.** Mina's talk ends in the question after 2 presses of A; Yes fades and hands
  over (19 frames to the hand-over, the station lit 40 frames after the press); the return arrival's entry (0x0026).
  Fusion's own release runs on its own record as for Samus (pose 0x20, lowered one pixel a frame from y 119 to 178,
  then 0x39 at frame 91). He is drawn standing in the ship's beam from where the ship's hull stops hiding the hero,
  as Samus's code carries him on elevators (`soma_gfx.c`, the ride's drawing; Samus is hidden by the hull in the same
  frames: compared at frame 60); then he walks. The Soma unit is switched on with his own HP (320).
- **Back: nothing to repair.** Walked away and back under the ship, he is boarded at frame 123 (Fusion's lock and
  pull-up on Samus's code), the departure follows 2 frames later, the ship leaves alone (323 frames, no station, no
  impact) and the hand-over comes 20 frames after it has gone; he arrives in 00-00, free, with Arikado there.
- **"Go to the station?"** (`src/aria/mode.c`): the question's text is the return's only once the station has been
  visited in this adventure, which the kernel already knows: Fusion's live copy of the active file is valid
  (`kernel_save_live_valid`), written by the ship's departure, a Fusion exit. New as SOMA has none; Samus starts on
  the station. Measured by the span of the text's own pixels: 93 px on his first trip, 115 px on Arikado's question
  after it (the Samus mode's 116, m7 8.2, within the measure). Mutation `always` (`ARIA_MUT_ALWAYS_RETURN`): 115 px
  on the first trip; fails.
- **The check `soma-mode`** (`tools/emu_checks/samus_mode.py`, the same image as `samus-mode`): castle, question,
  yes, board, again, as listed in its docstring. About 25 s with one emulator.

Not done in this piece: a station death or Continue in the mode as Soma (the restore paths are the heroes' own,
checked elsewhere, not in the mode's image); his ride drawing while the ship pulls him up (he stands, as on every
ride).

## 11. Built: his moves (2026-11-17)

The lead: "Free back dash, no free slide". In the playtest mode's image the visitor's grant is the back-dash alone
(`src/soma/numbers.h` `SOMA_MODE_ABILITIES` 0x01, chosen in `hero.c` when the image is built with `AOF_SAMUS_MODE`);
the slide, like every other ability soul, comes from his record (Skeleton Blaze, ability soul 1, owned and switched
on). Other images keep the back-dash and the slide (`SOMA_VISITOR_ABILITIES` 0x03). VERIFIED by `soma-mode`, extended:

- **First trip** (a new game's Soma owns no ability soul): his abilities on the station are 0x01; L starts a back-dash
  (the Soma unit's move byte 3); DOWN+A does not slide (never 2).
- **Second trip**, with Skeleton Blaze put in his castle record (Aria's player block 0x02013392 and 0x02013396, as
  Aria's soul menu leaves them): 0x03, and DOWN+A slides.
- Mutation `slide` (`SOMA_MUT_MODE_SLIDE`, both moves given as elsewhere): the first trip's abilities 0x03 and a slide;
  fails.

Found on the way, nothing of ours: after the ship lowers him he stands in Fusion's facing pose until LEFT or RIGHT is
pressed, as after an elevator ride (`m4-survey-station.md` 1); a back-dash or a slide pressed before that does nothing.
Fusion's own release leaves Samus in the same pose. The check taps RIGHT first.

## 12. His menu: the survey (2026-11-17)

The third piece. Surveyed, not built. Spike `tools/spikes/soma-mode/menu.py` (the mode's image, New as SOMA, the
station, START, R, pictures in `build/soma-mode/menu/`).

**What there is.** On the station START opens Fusion's pause screen on the map, as for Samus (Fusion game mode 3);
R on the map opens the status page and L the sleep page (mf `pause_screen_map.c`, read). MARS's base turns the status
page into its equipment toggles (`ref/mars-fusion-asm/src/nonlinear/item-select.s`, read: "Repurpose the samus status
menu to enable and disable upgrades"): Fusion's own status layout, its counters row (energy, missiles, power bombs,
metroids), five boxes of upgrade names (beam, missile, bomb, suit, misc) drawn from the status screen's own graphics
tiles, Samus's picture in the middle, and the debug menu's cursor, which moves between the boxes' rows, A switching
one. With Soma as the hero it shows Samus: ENERGY 99 and her empty boxes (VERIFIED, `2-status.png`). B and START bring
him back to play, still the hero (VERIFIED).

**The page, proposed.** While Soma is the hero, R on the map opens his page in place of hers, in the same frame and
with the same cursor:
- the counters row: his HP, MP and level for her energy, missiles, power bombs and metroids;
- his boxes for hers: BULLET, GUARDIAN and ENCHANT (the equipped red, blue and yellow soul), WEAPON, ARMOR and
  ACCESSORY, and ABILITY (each owned ability soul, switched on or off as in Aria's own menu); the cursor moves along the
  rows as MARS's does, LEFT and RIGHT step through what he owns of that kind (souls owned, equipment held), A switches
  an ability; an ITEM row uses a healing item (Aria's own effect figures, read from its item table);
- his picture for hers: Aria's own pause-menu portrait of Soma (Aria's ROM; the castle's menu draws it).

**What it needs.**
- **Text.** Fusion's status names are tiles of its own graphics, not a font. His names (120 souls, the castle's
  weapons, armour, accessories and items) are Aria's own strings, read from Aria's ROM in the image at run time (the
  whole cartridge is mapped while Fusion runs) and decoded through Aria's character table (`ref/cvaos/charmap.txt`),
  drawn with the kernel's font (`src/kernel/font.c`: 64 glyphs, capitals, digits and punctuation, 6 x 7), which the
  front end already draws on a BG layer. Nothing of Aria's text engine runs on the station.
- **His record.** What he owns and has equipped is his kernel record (Aria's player block: +0x0C weapon, +0x0D to +0x0F
  the red, blue and yellow soul, the soul inventories at +0xC0, +0xF8, +0x112, the ability souls at +0x136 and
  +0x13A; `seeds/soma-demo-100.json`, `src/soma/hero.c`). The page writes his choices there and the Soma unit takes
  them at once (its weapon and red soul resolve, `combat.c` `sc_resolve`; the abilities, `hero.c`); they leave the
  station with his record at the next exit or save.
- **His figures.** Equipment changes his attack and defence, which the station's damage rules still take as constants
  (`numbers.h` H4); the page's piece reads his equipment's figures from Aria's tables for them, as a step of the
  balance piece.
- **VRAM.** The status page's BG tiles and map are the pause screen's own (mf `pause_screen.c`: the status tilemap
  decompressed into its buffer); his text needs a free run of BG tiles in the pause screen's character block, to be
  measured with a canary as the units' RAM was.

**A stopgap, if the page is slow to come:** in play, SELECT steps the red soul and L+SELECT the blue through what he
owns, with the soul's name shown for a second (`feasibility-soma-in-fusion.md` 7, its first version), so that the
gate souls can be played before the page exists. Not proposed unless the page stalls.

**Estimate:** 2 aw as in section 8 (text and portrait 0.5, the rows and cursor 0.75, his record and the unit's
re-reading 0.5, items 0.25).

## 13. Built: his page, first version (2026-11-17)

**Retired 2026-11-19** (the lead: R on the map shows MARS's own page for both heroes; his things live in his START
menu, `m9-soma-menu.md` 8). The page and its patch are built only with the mutation define `SOMA_MUT_OLD_PAGE`. What
follows is the page as it was, and sections 14, 15, 21 and 22 that grew it.

His menu's first step, read-only: while Soma is the hero, R on the pause screen's map opens his page in place of
MARS's status page. VERIFIED unless marked; `src/soma/menu.c`, patch `soma-status-page` (MARS bases only), check
`soma-mode` step page, spike `tools/spikes/soma-mode/menu.py` (`HERO=samus` for hers).

- **The hook.** MARS's status update (MARS address 0x0808DF30, `SamusStatusMenu_Update` of `item-select.s`) runs every
  frame of the status page, called from the pause screen at MARS address 0x08077160, where the `bl` is followed by a
  branch target, so the call site takes no long jump. Its own first eight bytes are straight code at a function entry
  (`push {r4-r7, lr}`; r2 = `gChangedInput`, 0x030011EC; r4 = 0x03001488: read from the MARS base built here), so a long
  jump through r3 replaces them: `soma_status_entry` re-does them and goes on at 0x0808DF38 for Samus (her page is
  MARS's as before: looked at, `s2-status.png`), and runs his page while the Soma unit's switch is set.
- **The page.** BG0, which the status page leaves off (DISPCNT 0x7E00: measured), with char base 1 and screen block
  12 (tiles 256-319 of char block 1, zero on the status page: measured, with tiles 320-383 for the 64 glyphs of the
  kernel's font) and palette row 15 (index 2 white, 3 black: read). The pause screen writes DISPCNT every VBlank from
  its own copy (`PAUSE_SCREEN_DATA.dispcnt`, 0x030016EC, read in `PauseScreenVBlank` 0x080768A4) and BG0's offsets from
  `gBackgroundPositions` (0x030000C8), so the page switches BG0 on (and the windows off) through that copy, sets BG0CNT
  itself and puts all of it back when he leaves (B, L, R as MARS's own exit does, or START), with its tiles zeroed.
  MARS's cursor sprite is hidden while it is up.
- **What it shows:** SOMA CRUZ, HP and MP with his record's maxima, the equipped red, blue and yellow soul and his
  weapon, by Aria's own names from Aria's English string table in the image (0x08506B38; its pointers are relocated
  with the rest of Aria: read in the image), DSVEdit's text ranges (red souls from string 0xE3, blue 0x11A + n, yellow
  from 0x133, weapons from 0x7B). A new game's Soma: HP 320/320, MP 80/80, WINGED SKELETON, no blue or yellow soul,
  KNIFE (looked at, `build/soma-mode/menu/2-status.png`). That a new Soma's weapon byte 0 is the Knife is the string
  table's order (string 0x7B is "Knife": read); ASSUMED that the byte counts from it.
- **The check:** `soma-mode` page: drawn, its text read back from BG0's map (SOMA CRUZ on row 3, WINGED SKELETON on row
  8), B back to the map with the page's tiles zero, START back in play with him still the hero. Mutation `nopage`
  (`SOMA_MUT_NO_PAGE`): MARS's page for him; fails.
- **RAM:** 0x03006138-0x0300613F (free in the Soma unit's map, `m3-heroes.md` 6): the DISPCNT copy and BG0CNT from before
  the page, the drawn byte, a count of pages shown.

Not yet: choosing (the rows, LEFT and RIGHT through what he owns, writing his record), his abilities, items, his
picture; a vanilla Fusion base has no such page (the patch is MARS's only).

## 14. Built: choosing his souls on the page (2026-11-17)

His page now chooses. UP and DOWN move a cursor (`>`) over the three soul rows (BULLET, GUARDIAN, ENCHANT); LEFT and
RIGHT step through the souls of that kind he owns, with none between the last and the first. Owned is Aria's own
inventory in his record (a nibble a soul: red from the player block's +0xC0, indexes 0-54; blue from +0xF8, 1-24;
yellow from +0x112, 0-34), the equipped byte the index plus one (the blue's index itself: its index 0 is unused). The
names follow the same numbering in Aria's string table: string 0x133 is Undine and 0x134 Skula (yellow 1 and 2),
0x11A the unused blue Cagnazzo, 0x132 Death (blue 24), 0x156 Grave Keeper and 0x15B Galamoth (the ability souls):
read in the image. When he leaves the page after a change, his record takes it at once (`hero.c`
`soma_hero_rec_commit`: his HP and MP now, the check, and the kernel's copy through `kernel_hero_write`, an exit's
write of his record, never a commit), and the unit takes his weapon and red soul from it again (`combat.c`
`sc_resolve`). Nothing is changed when his record was not valid at the arrival.

VERIFIED by `soma-mode` page: RIGHT on BULLET shows "-" (a new game's Soma owns only the Winged Skeleton); after B his
record on the chip has the red byte 0; the page again and RIGHT: WINGED SKELETON, and 1 on the chip. INFERRED: the
chip's rules hold for this write (the same kernel call an exit makes); the write trace was not looked at for it.
Blue and yellow souls are chosen and kept but do nothing on the station yet (section 5).

## 15. Built: his ability souls on the page (2026-11-17)

Below his weapon, ABILITY and a row for each of Aria's six ability souls (Grave Keeper to Galamoth, strings 0x156
to 0x15B): its name and ON or OFF when he owns it, "-" when he does not. The cursor walks all nine rows (the three soul
kinds, then the six); A switches the ability soul under it on or off, as Aria's own menu does (the switch bits at the
player block's +0x13A). When he leaves the page after a change, his record takes it (section 14) and his abilities on
the station are worked out again from it (`hero.c` `soma_hero_abilities`, the arrival's own rule, now a function of
its own: the visitor's grant, then each ability soul owned and switched on). VERIFIED by `soma-mode` again: with
Skeleton Blaze owned and on, its row reads ON; A turns it OFF; back in play his abilities are 1 and DOWN+A does not
slide. Looked at: a new game's Soma, every ability row "-" (`build/soma-mode/menu/2-status.png`).

Left of his menu: the weapon, armour and accessory rows (the castle's equipment needs his inventory of items read
from his record first), healing items, his picture.

## 16. The raised one-block holes, counted (2026-11-17)

The count section 4.1 asked for, before the mid-air slide is built. Spike `tools/spikes/soma-mode/raised_holes.py`
(the hero-gates room reader and its model of a one-block passage: a run of two or more free blocks with something solid
or breakable right above and below; shape only, INFERRED as in `port-hero-gates.md`; the list in
`build/soma-mode/raised_holes.json`). Each passage's two mouths are judged from the cell outside them:

| Mouth | Count | What Soma needs |
|---|---|---|
| closed (solid outside) | 149 | nothing: the passage's other end |
| at floor level (floor under the outside cell) | 97 | the slide, standing |
| raised, open above (free outside, free under it, free above it) | 38 | the mid-air slide at a jump's height: drops 1-9+ blocks (5, 5, 4, 6, 3, 4, 2, 1, 8 for 1, 2, ... 9 or more) |
| raised, lidded (free outside, free under it, a block right above it) | 80 | **more than the mid-air slide**: no upright body fits at the mouth's height there, so only a body one block high reaches it, rising from below |

118 raised mouths in 65 rooms (Main Deck 22, Sectors 1 to 6: 6, 20, 9, 35, 17, 9). The lidded ones are the station's
ball-only pockets, mostly at the top of a one-block-wide vertical shaft, which Samus climbs as a ball with bombs:
**75 such shafts in 44 rooms** (three or more free cells with something solid or breakable on both sides). Measured
in no room by hand; the figures are the model's.

**What this means for decision 3** (the mid-air slide, with room edits for what it cannot reach): the mid-air slide
reaches the 38 open raised mouths. The 80 lidded ones would be room edits, or a way for his one-block body to rise.
Ideas for the lead (not decided):
- **A slide that hops**: in the slide's body he may jump while the ceiling is low (a hop of a block or two), so that he
  climbs a one-wide shaft and enters a pocket as Samus's ball does with bombs. A new move, no new art (the slide's
  frames).
- **Giant Bat's form** fits one-block spaces in Aria; as the plan has it, it comes late (the Wave Core-X's spot), so
  the pockets on the early route would still need edits.
- **Room edits** for the pockets on the route (how many lie on the route the placement's order uses is for the
  generator to say).

**Round 3 (2026-11-18):** lane P's walk (`m8-soma-pickups.md` 17) meets them on the first slice's way: after
Arachnus, 0/14's way on is a lidded mouth (no way out of 0/38 and 0/14 with Skeleton Blaze); Zazabi's room 2/0 is left
only by one-block doors (door 3 at the top of a one-wide shaft through a Power Bomb block); and 0/38's raised mouth
takes the double jump's A held exactly 4 frames (a 3 px window). Still the lead's choice.

## 17. Built: the mid-air slide (2026-11-17)

Idea A of section 4.1, as decided (decision 3). In the Soma mode's image, with the slide's soul (Skeleton Blaze, his
ability bit 1), DOWN+A in the air starts his slide there: the slide's body (one block high), its speed, sound and
length, as on the ground (`soma.c`, before the double jump, which A alone still is). A slide begun in the air does not
end on leaving the ground, as a ground slide does; it runs its length in the air and goes on as a slide when it lands,
ending crouched under a low ceiling as before. So at the top of a jump he slides into a hole whose mouth is open above
(the 38 of section 16). RAM 0x03006176 (the flag) and 0x03006177 (slides begun in the air), free after the moves'
block (`m3-heroes.md` 6).

VERIFIED by `soma-mode` (the second trip, Skeleton Blaze in his record): a jump, DOWN+A in the air: one slide begun in
the air and 10 of the next 10 frames a slide while he is off the ground. Mutation `noairslide`
(`SOMA_MUT_NO_AIR_SLIDE`): none; fails. Not done: a real raised mouth walked into (the check proves the move, not a
room); the lidded pockets (section 16) wait for the lead.

## 18. The placement, a first table for the lead (2026-11-17)

(Round 2: the table as built is `seeds/soma-pickups.json` (`m8-soma-pickups.md` 2); the Quarantine Bay is Main Deck
room 71, whose tank is now written into the loaded room so Malphas is taken on his first visit (`m8-soma-pickups.md`
12); how far a new Soma gets by himself is `m8-soma-pickups.md` 13.)

`tools/soma_pickups.py table` deals the castle's own room pickups onto the station's spots by the approved rules
(sections 3.1 and 3.2, and the lead's later word: every soul, the canisters holding several). First version: the
spots in vanilla Fusion's order (the ability spots in MARS's list order, which is the story's; the others by the
sector's first visit in vanilla, Main Deck, Sectors 1, 2, 4, 3, 6, 5, then by room), not yet by what Soma can reach
with his gates, which the generator still has to walk (section 3.2). The castle's 28 weapons, 23 armour and
accessories and 34 consumables (the two castle maps left out) in vanilla Aria's order (the castle's areas in DSVEdit's
order, then by room); the weapons at the three weapon spots are the castle's first, middle and last weapon pickups;
the Energy Tank spots take the 17 HP items and the first 3 MP items; the 24 canisters among the other spots and the
Sector 4 data room's share the 106 souls not given otherwise, 4 or 5 each, in each kind's index order (ASSUMED to follow
the castle's enemies), early souls at early spots. Names are Aria's own, read from its string table; nothing of MARS's
list is copied (the patcher clone is read at run time).

What to look at: whether the weapons and the souls come early enough (the order is the story's, not a walk), and the
canisters' mix of red, blue and yellow souls.

| # | Where | Spot | Fusion's item | Soma gets |
|---|---|---|---|---|
| 1 | Main Deck, room 39 | Main Deck Data | Missiles | Slime (red) |
| 2 | Main Deck, room 38 | Arachnus | Morph Ball | Skeleton Blaze (ability) |
| 3 | Sector 1, room 40 | Charge Core X | Charge Beam | weapon: Vjaya |
| 4 | Sector 2, room 8 | Tro Data | Bombs | Buer (blue) |
| 5 | Sector 2, room 18 | Zazabi | Hi Jump | Malphas (ability) |
| 6 | Sector 4, room 42 | Serris | Speed Booster | Black Panther (blue) |
| 7 | Sector 3, room 21 | Pyr Data | Super Missiles | Flying Armor (blue) |
| 8 | Sector 6, room 13 | Mega X | Varia Suit | Galamoth (ability) |
| 9 | Sector 5, room 5 | Arc Data 1 | Ice Missiles | Undine (yellow); since 2026-11-19 with Catoblepas (blue), Cockatrice (red) (61) |
| 10 | Sector 3, room 25 | Wide Core X | Wide Beam | weapon: Hrunting; since 2026-11-19 with Mandragora (red) (62) |
| 11 | Sector 5, room 5 | Arc Data 2 | Power Bombs | Mandragora (red); since 2026-11-19 nothing: MARS never gives it (62) |
| 12 | Main Deck, room 86 | Yakuza | Space Jump | Hippogryph (ability) |
| 13 | Sector 2, room 22 | Nettori | Plasma Beam | weapon: Joyeuse |
| 14 | Sector 5, room 20 | Nightmare | Gravity Suit | Skula (yellow) |
| 15 | Sector 4, room 4 | Aqa Data | Diffusion Missiles | canister: Harpy, Erinys, Une, Needles, Mimic |
| 16 | Sector 6, room 16 | Wave Core X | Wave Beam | Giant Bat (blue) |
| 17 | Sector 1, room 27 | Ridley | Screw Attack | Giant Ghost (blue) |
| 18 | Main Deck, room 38 |  | Energy Tank | Potion |
| 19 | Main Deck, room 50 |  | Energy Tank | Potion |
| 20 | Main Deck, room 84 |  | Energy Tank | Potion |
| 21 | Sector 1, room 5 |  | Energy Tank | Potion |
| 22 | Sector 1, room 30 |  | Energy Tank | High Potion |
| 23 | Sector 1, room 40 |  | Energy Tank | Melon |
| 24 | Sector 2, room 17 |  | Energy Tank | High Potion |
| 25 | Sector 2, room 21 |  | Energy Tank | High Potion |
| 26 | Sector 2, room 54 |  | Energy Tank | Tasty Meat |
| 27 | Sector 4, room 10 |  | Energy Tank | Pudding |
| 28 | Sector 4, room 41 |  | Energy Tank | Super Potion |
| 29 | Sector 3, room 8 |  | Energy Tank | Super Potion |
| 30 | Sector 3, room 19 |  | Energy Tank | Super Potion |
| 31 | Sector 3, room 28 |  | Energy Tank | High Potion |
| 32 | Sector 6, room 26 |  | Energy Tank | High Potion |
| 33 | Sector 6, room 34 |  | Energy Tank | Super Potion |
| 34 | Sector 6, room 38 |  | Energy Tank | Super Potion |
| 35 | Sector 5, room 12 |  | Energy Tank | Mind Up |
| 36 | Sector 5, room 14 |  | Energy Tank | High Mind Up |
| 37 | Sector 5, room 34 |  | Energy Tank | Mind Up |
| 38 | Main Deck, room 7 |  | Missile Tank | armour/accessory: Lucky Charm |
| 39 | Main Deck, room 17 |  | Power Bomb Tank | weapon: Cestus |
| 40 | Main Deck, room 35 |  | Missile Tank | canister: Grave Keeper, Bat, Skeleton, Merman |
| 41 | Main Deck, room 45 |  | Missile Tank | weapon: Short Sword |
| 42 | Main Deck, room 46 |  | Infant Metroid | armour/accessory: Cape |
| 43 | Main Deck, room 47 |  | Power Bomb Tank | canister: Zombie Officer, Axe Armor, Iron Golem, Skull Archer |
| 44 | Main Deck, room 51 |  | Missile Tank | weapon: Lance |
| 45 | Main Deck, room 54 | Auxiliary Power | Infant Metroid | armour/accessory: Leather Plate |
| 46 | Main Deck, room 57 |  | Power Bomb Tank | weapon: Yasutsuna |
| 47 | Main Deck, room 69 |  | Missile Tank | canister: Killer Fish, Dead Warrior, Blue Crow, Peeping Eye, Zombie Soldier |
| 48 | Main Deck, room 69 | Animals | Infant Metroid | armour/accessory: Armor of Fire |
| 49 | Main Deck, room 71 |  | Missile Tank | armour/accessory: Copper Plate |
| 50 | Main Deck, room 72 |  | Missile Tank | armour/accessory: Scarf |
| 51 | Main Deck, room 73 |  | Missile Tank | canister: Ghost, Witch, Succubus, Siren |
| 52 | Sector 1, room 17 |  | Missile Tank | Anti-Venom |
| 53 | Sector 1, room 17 |  | Missile Tank | weapon: Bamboo Sword |
| 54 | Sector 1, room 17 |  | Missile Tank | canister: Tiny Devil, Flesh Golem, Durga, Tsuchinoko |
| 55 | Sector 1, room 32 |  | Infant Metroid | weapon: Tallhammer |
| 56 | Sector 1, room 39 |  | Power Bomb Tank | weapon: Rapier |
| 57 | Sector 1, room 43 |  | Missile Tank | armour/accessory: Silk Robe |
| 58 | Sector 1, room 44 |  | Missile Tank | canister: Rock Armor, Final Guard, Student Witch, Giant Worm |
| 59 | Sector 1, room 47 |  | Power Bomb Tank | Uncurse Potion |
| 60 | Sector 1, room 50 |  | Missile Tank | weapon: Hammer |
| 61 | Sector 1, room 52 |  | Power Bomb Tank | canister: Arachne, Wooden Golem, Fleaman, Great Armor, Evil Butcher |
| 62 | Sector 2, room 6 |  | Missile Tank | armour/accessory: Heart Pendant |
| 63 | Sector 2, room 9 |  | Missile Tank | weapon: Broadsword |
| 64 | Sector 2, room 10 |  | Missile Tank | weapon: Whip Sword |
| 65 | Sector 2, room 25 |  | Missile Tank | canister: Zombie, Waiter Skeleton, Catoblepas, Lubicant (Catoblepas to row 9 since 2026-11-19, 61) |
| 66 | Sector 2, room 27 |  | Missile Tank | Ancient Book 1 |
| 67 | Sector 2, room 31 |  | Missile Tank | weapon: Bastard Sword |
| 68 | Sector 2, room 33 |  | Missile Tank | canister: Altair, Mudman, Headhunter, Bone Pillar |
| 69 | Sector 2, room 42 |  | Missile Tank | armour/accessory: Samurai Armor |
| 70 | Sector 2, room 47 |  | Power Bomb Tank | weapon: Cutall |
| 71 | Sector 2, room 50 |  | Power Bomb Tank | Mana Prism |
| 72 | Sector 2, room 50 |  | Power Bomb Tank | canister: Cockatrice, Werewolf, Basilisk, Cagnazzo (Cockatrice to row 9 since 2026-11-19, 61) |
| 73 | Sector 2, room 54 |  | Power Bomb Tank | armour/accessory: Sherman Ring |
| 74 | Sector 2, room 55 |  | Power Bomb Tank | weapon: Dainslef |
| 75 | Sector 2, room 55 |  | Missile Tank | Ancient Book 2 |
| 76 | Sector 4, room 6 |  | Power Bomb Tank | canister: Big Golem, Man-Eater, Arc Demon, Ukoback |
| 77 | Sector 4, room 13 |  | Missile Tank | High Mind Up |
| 78 | Sector 4, room 13 |  | Missile Tank | armour/accessory: Ninja Suit |
| 79 | Sector 4, room 15 |  | Missile Tank | canister: Kicker Skeleton, Shadow Knight, Fish Head, Poison Worm |
| 80 | Sector 4, room 17 |  | Missile Tank | Mind Up |
| 81 | Sector 4, room 23 |  | Power Bomb Tank | armour/accessory: Pitch Black Suit |
| 82 | Sector 4, room 24 |  | Power Bomb Tank | weapon: Burtgang |
| 83 | Sector 4, room 28 |  | Missile Tank | canister: Disc Armor, Creaking Skull, Ectoplasm, Nightmare |
| 84 | Sector 4, room 33 |  | Missile Tank | weapon: Mystletain |
| 85 | Sector 4, room 36 |  | Missile Tank | armour/accessory: Pendant |
| 86 | Sector 4, room 38 |  | Missile Tank | canister: Gargoyle, Dryad, Medusa Head, Ripper, Skeleton Knight |
| 87 | Sector 4, room 38 |  | Power Bomb Tank | armour/accessory: Elfin Robe |
| 88 | Sector 4, room 46 |  | Missile Tank | weapon: Rahab's Sword |
| 89 | Sector 3, room 3 |  | Missile Tank | High Mind Up |
| 90 | Sector 3, room 6 |  | Missile Tank | canister: Werejaguar, Persephone, Minotaur, Weretiger |
| 91 | Sector 3, room 8 |  | Power Bomb Tank | Mana Prism |
| 92 | Sector 3, room 9 |  | Missile Tank | weapon: Milican's Sword |
| 93 | Sector 3, room 12 |  | Power Bomb Tank | armour/accessory: Armor of Water |
| 94 | Sector 3, room 19 |  | Missile Tank | canister: Biphron, Golem, Alura Une, Triton |
| 95 | Sector 3, room 25 | Boiler | Infant Metroid | weapon: Ronginus' Spear |
| 96 | Sector 3, room 28 |  | Missile Tank | weapon: Handgun |
| 97 | Sector 3, room 30 |  | Power Bomb Tank | canister: Beam Skeleton, Devil, Skull Millione, White Dragon |
| 98 | Sector 3, room 33 |  | Missile Tank | Ancient Book 3 |
| 99 | Sector 3, room 34 |  | Missile Tank | armour/accessory: Rune Ring |
| 100 | Sector 3, room 35 |  | Power Bomb Tank | weapon: Osafune |
| 101 | Sector 3, room 35 |  | Power Bomb Tank | canister: Giant Skeleton, Quezlcoatl, Gladiator, Manticore, Demon Lord |
| 102 | Sector 3, room 37 |  | Power Bomb Tank | armour/accessory: Eversing |
| 103 | Sector 6, room 0 |  | Missile Tank | armour/accessory: Gold Ring |
| 104 | Sector 6, room 15 |  | Missile Tank | canister: Gorgon, Flame Demon, Curly, Lightning Doll |
| 105 | Sector 6, room 18 |  | Power Bomb Tank | weapon: Laevatain |
| 106 | Sector 6, room 18 |  | Missile Tank | armour/accessory: Black Cloak |
| 107 | Sector 6, room 24 |  | Missile Tank | armour/accessory: Olrox's Suit |
| 108 | Sector 6, room 30 |  | Missile Tank | canister: Dead Crusader, Valkyrie, Red Crow, Sky Fish |
| 109 | Sector 6, room 30 |  | Missile Tank | weapon: Balmung |
| 110 | Sector 6, room 39 |  | Power Bomb Tank | armour/accessory: Rare Ring |
| 111 | Sector 6, room 39 |  | Power Bomb Tank | canister: Bomber Armor, Red Minotaur, Lilith, Legion |
| 112 | Sector 5, room 4 |  | Power Bomb Tank | armour/accessory: Dracula's Tunic |
| 113 | Sector 5, room 4 |  | Missile Tank | Mana Prism |
| 114 | Sector 5, room 18 |  | Power Bomb Tank | weapon: Gungner |
| 115 | Sector 5, room 22 |  | Power Bomb Tank | canister: Imp, Bael, Balore, Killer Doll, Stolas |
| 116 | Sector 5, room 23 |  | Power Bomb Tank | armour/accessory: Satan's Ring |
| 117 | Sector 5, room 26 |  | Power Bomb Tank | Mana Prism |
| 118 | Sector 5, room 30 |  | Missile Tank | weapon: Kaladbolg |
| 119 | Sector 5, room 33 |  | Missile Tank | canister: Alastor, Nemesis, Ghost Dancer, Killer Mantle |
| 120 | Sector 5, room 36 |  | Power Bomb Tank | weapon: Claimh Solais |
| 121 | Sector 5, room 47 |  | Power Bomb Tank | High Mind Up |
| 122 | Sector 5, room 50 |  | Power Bomb Tank | canister: Death, Kyoma Demon, Gremlin, Chronomage |
| 123 | Sector 5, room 51 |  | Missile Tank | Mana Prism |

## 19. Groundwork: his equipment rows and his experience (2026-11-17)

Read, not built; for the next pieces.

- **Equipment in his record** (cvaos `ewram.h`, Aria's player block from 0x0201325C, read): equipped weapon +0x0C,
  armour +0x10, accessory +0x11; counts held: items +0x38 (32), weapons +0x58 (59), armour +0x93 (25), accessories
  +0xAC (20). Aria's new game (`sub_08014548`, read) sets weapon count [0] and armour count [0] to 1 and the equipped
  bytes to 0: so an equipped byte is the index itself (weapon 0 the Knife, armour 0 Casual Clothes: their names are
  strings 0x7B and 0xB6, read in the image) and the counts include what he wears. For the accessory, whose count the
  new game leaves at 0 with the byte 0, whether 0 is "none" or the Cape (string 0xCF) is not established.
  **Corrected in section 21:** the accessory byte is 0x19 + its index (one list with the armour), and none is 0xFF
  (measured in his record). Names:
  items from string 0x5B (Potion), weapons 0x7B (Knife to Valmanway), armour 0xB6 (Casual Clothes to Army Jacket),
  accessories 0xCF (Cape to Chaos Ring): read.
- **Experience on the station.** His swing (`soma.c`) and his spear (`combat.c`) take a station enemy's health through
  Fusion's own `ProjectileDealDamage` (0x080835F8), the sprite's health at its +0x14; a kill is that health reaching 0
  at one of those two calls, so the award needs no new patch. His figures in the record: level +0x1D, HP +0x1E, MP
  +0x20, maximum HP +0x22 and MP +0x24, STR, CON, INT, LCK +0x26 to +0x2D, experience (u32) +0x30, gold +0x34.
  Aria's level-up rule is its `sub_08014720` (the one other function that reads the level and the experience: to read
  next), which the station has to apply itself (none of Aria's code runs there). The amount per kill (decision 8): from
  the Fusion enemy's own health in its stat table, scaled to vanilla Aria's curve.
- **More for the experience piece** (read the same day): Aria's level-up is `sub_08033CAC` (cvaos `code_08033CAC.c`,
  decompiled): while the level is under 99 and his experience reaches f(level + 1), f(x) = x (x + 1) (3x + 8): maximum
  HP + 12, maximum MP, STR and CON from Aria's tables at 0x080E1E08, 0x080E1DCC and 0x080E1DE0 (indexed by level / 5),
  INT from 0x080E1DF4 (but + 1 on every level divisible by four), LCK + 1, level + 1; to be read from Aria's ROM in the
  image at run time, not copied. Fusion's enemy health for the amount per kill: `sPrimarySpriteStats` (7 halfwords an
  enemy, health first), US address 0x082E4D4C (the reference symbol list `ref/mf-zm-info/sym/mf_u.sym`; its rows read
  as stats in the user's ROM); a sprite's id at +0x1D, its health at +0x14, and `properties` +0x34 bit 7 marks a
  secondary sprite (mf `sprite.h`), which that table does not cover. The swing's kill is already counted where its
  hit leaves the health at 0 (`soma.c` `W.kills`); the spear's is at `combat.c`'s call. His record's experience and
  level are only rewritten by the store at an exit, which reads the record back from the kernel first (`hero.c`), so
  the piece must keep its changes across that read.

## 20. Built: experience from station kills (2026-11-17)

Plan 5 and decision 8 ("experience from each Fusion enemy's health, scaled to vanilla Aria's curve, tuned after a
first play"). `src/soma/hero.c` `soma_hero_kill`, called where his swing (`soma.c`) or his spear (`combat.c`) leaves a
sprite's health at 0 after Fusion's own `ProjectileDealDamage`; the factor in `src/soma/numbers.h`
`SOMA_EXP_PER16`; spike `tools/spikes/soma-mode/exp_scale.py`; check `soma-exp` and `soma-exp-mars-demo`.

- **The amount.** A killed primary sprite gives its spawn health in Fusion's own stat table (`sPrimarySpriteStats`,
  read from the image at run time; sprite id at the sprite's +0x1D) times the area's factor / 16, at least 1.
  Secondary sprites (properties +0x34 bit 7) give nothing: that table does not cover them. VERIFIED by the check.
- **The factor** (provisional, for the lead to tune). The spike sums, from both ROMs, every non-boss enemy placed in
  every room once (Fusion: each room's default enemy list and spriteset; Aria: each room's enemy entities and the
  enemy table's experience at +0x10, where Aria's kill code reads it, cvaos asm `code_08060B98.s` before `_08068450`):
  station health per area Main Deck 1326, Sectors 1 to 6: 1996, 3179, 2112, 3394, 2783, 855; castle experience
  Corridor 824, Chapel 756, Study 786, Dance Hall 3158, Inner Quarters 5800, Floating Garden 3346, Clock Tower 5360,
  Reservoir 27172, Arena 26720, Top Floor 23560, Forbidden Area 6710, Chaotic Realm 37700 (VERIFIED by the script; the
  boss lists are `enemy_scale.py`'s and the station's by name, INFERRED complete). Fusion's health hardly grows from
  sector to sector while Aria's experience grows a hundredfold, so one factor cannot follow Aria's curve: each area
  has its own, the castle areas of the same rank over the area's health, the station's areas in vanilla Fusion's
  order against the castle's in Aria's (Main Deck = Corridor; Sector 1 = Chapel and Study; 2 = Dance Hall and Inner
  Quarters; 4 = Floating Garden and Clock Tower; 3 = Reservoir; 6 = Arena and Top Floor; 5 = Forbidden Area and
  Chaotic Realm): per 16 of health 10, 12, 45, 206, 41, 255, 941 by Fusion's area number. So an area cleared once
  gives about what its castle areas give a vanilla Soma (INFERRED; the grouping is a choice, ASSUMED to suit the
  placement table's order, section 18). A Hornoad (health 4) gives 2 on the Main Deck and 3 in Sector 1.
- **Aria's level rule** (`sub_08033CAC`, cvaos `code_08033CAC.c`, read): while his level is under 99 and his
  experience reaches f(level + 1), f(x) = x (x + 1) (3x + 8): maximum HP + 12; maximum MP, STR and CON from Aria's
  tables at 0x080E1E08, 0x080E1DCC, 0x080E1DE0 (by level / 5); INT from 0x080E1DF4, but + 1 when the level is
  divisible by 4; LCK + 1. The tables are read from Aria's half of the image (`symbols.txt`), not copied. Experience is
  capped at 99,999,999 as Aria caps it. A level does not refill HP or MP: the function changes only the maxima (read;
  what Aria's `sub_080455BC`, called after a level gained, does was not read: ASSUMED the LEVEL UP sign). His unit's
  maxima (`SH`) follow at once, so refills and his page use the new ones.
- **Kept at the exit.** The growth lives in his record buffer (REC) until he leaves; the store at an exit or a station
  save re-reads the record from the kernel first (`hero.c`), so it now carries the growth's 17 bytes (level, maxima,
  stats, experience) across that read when a kill changed them (`SomaExp.grown`). Nothing else of the record changes.
- **Where:** every image with the hero units, not the mode only. The lead's rule since stage 5 is that his station
  behaviour copies the castle's, and the record already carries his level and experience between the worlds (a level
  gained in the castle is his on the station), so a kill counting in one world and not the other would be the odd
  case. And the demo images are where station enemies are near (the mode's start has none). The demo image's hash
  changes; no other behaviour of the demos does (INFERRED: the code runs only at a kill).
- **The check** (`tools/emu_checks/soma_exp.py`, the soma-life image with the test unit hero-probe): New as Soma, his
  record written from Aria's own player block with his experience at 83 (one short of level 2), a hand-over to Sector
  1's west tube room (room 49, soma-life's tube room; Sector 1's factor applies), a step, a Hornoad put at his chest
  (Fusion's own AI sets it up; health then set to 1), his swings until it dies (4 swings with the Knife). Then: the kill
  gave 3 (health 4 x 12 / 16); his record is level 2, maximum HP 332, MP 85, STR 11, CON 13, INT 12, LCK 10, experience
  86, as Aria's rule computed by the check with the tables read from the image; his unit's maxima 332 and 85; after the
  real exit (LEFT through the room's crossing) the chip's record holds the same; the chip's write trace is clean.
  VERIFIED on the vanilla and mars-demo bases. Mutations: `noexp` (`SOMA_MUT_NO_EXP`): nothing awarded, fails; `notkept`
  (`SOMA_MUT_EXP_NOT_KEPT`): the chip's record is the old one (level 1, experience 83), fails.
- **RAM:** 0x03006178-0x0300617F (`m3-heroes.md` 6): the growth flag, levels gained, the last award, kills, the last
  sprite id and area.

Found on the way, not changed: his standing slash does not reach a Hornoad on the floor. The slash's box runs from 18
to 39 px above his feet (`soma.c` sProf, measured in Aria in stage 4), the Hornoad is 16 px tall, so on flat ground he
must crouch to hit it (the crouched box is 13 px lower). The check puts the Hornoad at his chest. Whether Aria's own
slash reaches the castle's low enemies standing was not measured; for the lead's first play. **Answered in round 2
(lane W, `m8-soma-weapons.md` 16):** Aria's standing Knife does not reach them either (below 23 px tall, measured in
the castle); the station now uses Aria's own box, so it is the same there.

Not done: Aria's LEVEL UP sign on the station; a kill by the spear driven in a check (the same call, INFERRED);
Aria's x 1.2 for its player block's +4 bit 25 (its kill code applies it; what the bit means is not established); a
first visit with no valid record gains nothing (no level to raise).

## 21. Built: his equipment rows, level and experience on his page (2026-11-17)

His page (sections 13 to 15) now also chooses his weapon, armour and accessory, and shows his level and experience.
`src/soma/menu.c`; check `soma-mode` (page and again), mutation `noequip`.

- **The layout.** Row 3 SOMA CRUZ and LV; row 4 HP and MP with his maxima; row 5 EXP and NEXT (Aria's f(level + 1)
  less his experience); rows 6 to 8 the three souls; rows 9 to 11 WEAPON, ARMOR, ACCESSORY; row 12 kept for the items;
  rows 13 to 18 the six ability souls; the cursor walks the twelve rows. A new game's Soma: LV 1, EXP 0, NEXT 84
  (VERIFIED, read back from BG0's map).
- **The numbering**, from Aria's code and his record. The weapon byte (player block +0x0C) is the weapon's index, 0
  the Knife; the counts held are at +0x58 (59). Armour and accessories are one list in Aria: the armour byte (+0x10)
  0 to 0x18, the accessory byte (+0x11) 0x19 to 0x2C, the names from string 0xB6 on (cvaos `code_080211F0.c` tests the
  accessory byte against 0x29 and 0x2C, and 0x2C fills his MP, which is the Chaos Ring's effect; string 0xB6 + 0x2C =
  0xE2 reads CHAOS RING in the image: VERIFIED by the check); the counts at +0x93 (25) and +0xAC (20, accessory i at
  byte 0x19 + i). None is 0xFF: a new game's accessory byte in his record is 0xFF (VERIFIED, measured on the chip;
  section 19 had read 0 there, which was wrong), and Aria's weapon code reads 0xFF as no weapon (read). Section 19's
  open question is settled: 0 is not "none" but the first of the list.
- **Choosing.** LEFT and RIGHT on a row step through what he holds of that kind (Aria's counts, which include what he
  wears); the accessory has none (0xFF) between the last and the first; the weapon and armour always hold one
  (whether Aria lets him take them off was not looked at: ASSUMED not needed). His record takes the choice when he
  leaves the page, as the souls' (`hero.c` `soma_hero_rec_commit`), and the unit's weapon follows at once
  (`combat.c` `sc_resolve`): the swing's class, attack and drawing are the new weapon's.
- **The check** (`soma-mode` again, before Yes on the second trip): a second weapon (1, the Baselard), armour (1, the
  Cloth Tunic) and the first accessory (the Cape) are put among what he holds; on his page the three rows read KNIFE,
  CASUAL CLOTHES and "-"; RIGHT on each: BASELARD, CLOTH TUNIC, CAPE (Aria's names read from the image by the check);
  RIGHT once more on the accessory: "-"; LEFT: the Cape; after B his record on the chip holds 1, 1 and 0x19 (0, 0 and
  0xFF before) and the unit's weapon is 1. VERIFIED. Mutation `noequip` (`SOMA_MUT_NO_EQUIP_ROWS`): the rows do not
  choose; fails.

Not yet: armour and accessories change nothing on the station (his defence is still the constant of `numbers.h`;
the balance piece reads their figures from Aria's tables, section 12); the items row; his picture. The weapon's own
graphics are still the Knife's for every weapon (`m4-soma-combat.md` 7).

## 22. Built: his items on his page (2026-11-17)

The page's row 12 (cursor row 6; the ability souls move to cursor rows 7 to 12, screen rows 13 to 18 as before):
ITEM, the item's name and how many he holds; LEFT and RIGHT step through the items he holds (Aria's counts, player
block +0x38, 32 items, names from string 0x5B); A uses it. `src/soma/menu.c` `item_use`; check `soma-mode` again,
mutation `noitem`.

- **Aria's rule** (`sub_0804B36C`, cvaos asm `code_08040A38.s`, read; its caller `sub_0804B808` takes one from the count
  when it returns "used"). Each item's record is 16 bytes at vanilla 0x08505B3C (read from Aria's half of the image
  through `symbols.txt`): +8 its type, +0xA its amount. Type 0: if HP is under its maximum, HP + the amount, capped.
  Type 1: if MP is under its maximum, MP + maximum / (100 / amount), capped (the amount is a share in per cent). Type 2:
  if he has one of the ailment bits of the amount (player block +0x14), they are cleared. Type 3 (the spoiled food): HP
  - the amount, never under 1, if HP is over 1; type 0 instead when his flags (+4) have bit 20 (`sub_08021E38` tests
  that bit, read; which soul or item sets it was not looked at). Other types (the books, the keys) cannot be used. On
  the station HP and MP are the unit's own (his maxima from his record, section 20).
- **Not as Aria:** Aria's item sound is not played; Aria's first test (gEwramData + 0x344, bit 20, forbids any item) has
  no counterpart on the station (ASSUMED: a castle state); the station gives him no ailments, so a cure finds nothing
  unless his record came with one.
- **The check** (`soma-mode` again): two Potions put among his items in the castle, his HP set to 100 on the station;
  the item row reads POTION X2 (Aria's name from the image), A: HP 200/320 on the page and in the unit (the Potion's
  type 0 and amount 100 read from the image), X1; after B his record on the chip holds one Potion and HP 200.
  VERIFIED. Mutation `noitem` (`SOMA_MUT_NO_ITEM_USE`): A uses nothing; fails.
- **RAM:** 0x030061C0 the item row's item, 0x030061C1 items used (`m3-heroes.md` 6).

His menu's rows are now all there but his picture (section 12). What the souls, armour and accessories do on the
station is the gate souls' and the balance pieces' work.

## 23. Built: the Slime soul on the station, breaking missile blocks (2026-11-17)

The first gate soul (section 4: "Missile blocks: Slime Soul"). `src/soma/combat.c` (`slime_step`, the throw, the
drawing), spike `tools/spikes/soma-mode/slime.py`, check `soma-slime` and `soma-slime-mars-demo`.

- **Aria's Slime, read and measured.** Its use routine is `SkillSlimeUse` (0x0802CFC4) and its step `sub_0802CE20`
  (cvaos asm `code_080211F0.s`, read): the entity is made 12 px in front of him and 26 px above his feet, moves at
  3 px a frame (0x30000) at an angle of 0x1000 plus a random 0 to 0x3FF (in 1/65536 turns: 22.5 to 28.1 degrees
  below level, mirrored to 0x8000 minus that when thrown left), lives 256 frames (0x100), and each frame, after its
  move, tests 4 px below it (above while rising) and 4 px ahead: a floor or ceiling turns the angle to minus itself,
  a wall to 0x8000 minus itself; on a sloped floor Aria adds a turn by the slope's kind (0x4000, 0x5556 or 0x63D8,
  signed). Its record in Aria's red soul table: cost 20 MP, 2 at once, multiplier 140 (read from the image). Measured
  in Aria (the spike, Dance Hall 03-23 and a second room): velocity (-2.730, 1.242) px a frame thrown left (24.5
  degrees) and the floor turning it up (VERIFIED, as the code says); in the second room a turn from 155.5 to 64.2
  degrees, which is the floor's turn with the slope figure 0x63D8 subtracted (155.5 degrees reflected, less 140.6:
  63.9; INFERRED). Its picture: two 8 x 8 OAM entries in palette row 2, the tiles at vanilla 0x0825F31C and 0x200 after, the
  palette at 0x08266498 (found by matching Aria's VRAM against the ROM, as the spear's were).
- **On the station:** the same, in the unit's units (`combat.c`): the throw (UP+B with the Slime equipped, Aria's
  cost and limit from its table), the move, the two tests with Fusion's solid test (`ClipdataProcessForSamus`), the
  turns, the life, gone when it leaves the room. The random part of the angle comes from the unit's frame counter
  (ASSUMED: Aria's generator is not Fusion's). Where Aria pushes it out of a surface by the depth the collision returns,
  the station steps it back (INFERRED: the same line within a pixel; at a corner it stands one frame). Sloped floors
  are treated as flat (not built). Its picture is the first frame Aria shows (two tiles at OBJ tiles 0x84 and 0xA4,
  beside the spear's; the palette in OBJ row 2 through Fusion's Samus palette buffer, as the spear's); Aria's own
  animation of it is not followed. Sprites it touches take Aria's multiplier through the unit's scale, as the spear's
  hits (it flies on; ASSUMED, as for the spear).
- **Missile blocks.** Before each surface test, the test point goes through Fusion's own `ClipdataProcess` with the
  missile's action (CAA_MISSILE), as the spear's point does: a missile block there breaks (and a hatch opens) before
  the solid test, so the Slime passes where the block was. VERIFIED by the check.
- **The check** (`tools/emu_checks/soma_slime.py`, the soma-life image): the Slime owned and equipped in his record,
  MP 80, Sector 1's west tube room, two missile blocks (clip value 0x54) put on the floor 3 and 4 blocks ahead of him in
  the room's clipdata in RAM. UP+B: MP 80 to 60 (the table's 20); made at (+12, -26) px from his whole pixel (11.25
  and -26.75 from his position); 2.98 px a frame at 25.4 degrees; it turns up at the floor (step 19), down again under
  the tube's ceiling, back off the far wall; the first block's clip value is 0 afterwards (broken; Fusion drew the
  rubble). VERIFIED on the vanilla and mars-demo bases. Mutation `noblocks` (`SC_MUT_SLIME_NO_BLOCKS`): the blocks
  stay (0x54) and it turns at the first one; fails.
- **OBJ tiles** 0x84 and 0xA4 while a Slime is out (`m3-heroes.md` 6).

Not built: sloped surfaces' turns; Aria's animation of the Slime and its last 32 frames (Aria changes its animation
there); the slime's hit on an enemy beyond the spear's rule; a room's own missile blocks walked to (the check puts
them in RAM).

**Round 3 (2026-11-18):** the "once a throw" above is superseded for the Slime: it hits a sprite again 16 frames on,
as Aria's wait for the red souls has it, and a ricochet hits on both passes (`m8-soma-engine-r3.md` 3); at a door it
ends, as Aria's does (2); its animation and trail were built in section 39.

## 24. Built: Buer's soul on the station, breaking bomb blocks (2026-11-17)

The second gate soul (the lead: Buer for the bomb blocks, section 4). `src/soma/combat.c` (`guard_step`, the wheels'
drawing), spike `tools/spikes/soma-mode/buer.py`, check `soma-buer` and `soma-buer-mars-demo`.

- **Aria's Buer, read and measured.** `SkillBuerUse` (0x0802FF40) makes two wheels (`sub_0802FDE4`) at angles 0 and
  0x8000 (1/65536 turns) about a centre at his x and 16 px above his feet; the centre moves 0.25 px a frame to 20 px
  above them (to 8 px above while he crouches); the radius grows 1 px a frame to 28 (0x1C); each wheel sits at the
  centre plus the radius times (cos, sin) of its angle, then turns 0x200 (a turn in 128 frames), the angle rising when
  he faced right when it began and falling when left. Its record in Aria's blue soul table (0x080E192C, 12 bytes)
  has the toggle flag (+5 bit 1): R switches it on and off (the upkeep `sub_0802DF2C` ends it on a new press, or at
  0 MP). Off, the radius shrinks 2 px a frame and the wheels go. A wheel's box is 20 x 20 px (`sub_08042884(e,
  0x1414F6F6)`). All read; and measured in Dance Hall 03-23 by the spike: the centre at -16, -17, ... -20 px over the
  first 15 frames, the radius 1, 4, 7, ... 28 by frame 27, the wheels exactly opposite at 28 px, one MP every 12
  frames (80 to 70 in 144 frames with Aria's ordinary return of 1 every 64 beside it), and after R the radius 26,
  20, 14, 8, 2 and gone (VERIFIED). Its picture: a 16 x 16 cell (Aria's OBJ palette row 3), the tiles at vanilla
  0x081E01A8 (two, and two more 0x200 on), the palette at 0x0820B608 (found by matching Aria's VRAM). Aria also
  scatters small flames from each wheel every fourth frame (`sub_08045B44`): not built.
- **On the station:** the same rule each frame of his update (`guard_step`, before the thrown souls): R (pressed) with
  Buer equipped in his record (blue byte 4) and MP over 0 switches it on, R again or 0 MP off; the drain of 1 MP every
  12 frames; the radius, the centre (his crouch is the unit's move 1), the turn; then, for each wheel, its centre and
  the four mid-points of its 20 px box go through Fusion's own `ClipdataProcess` with the bomb's action (CAA_BOMB):
  a bomb block there breaks, and a bomb chain starts, as a bomb's blast does. The wheels are drawn as Aria's cell
  (OBJ tiles 0x86-0x87 and 0xA6-0xA7) in OBJ row 2, which they share with a thrown soul's colours (a thrown soul's
  wins while one is out: ASSUMED rare, as both need MP). At his own drawing depth, so the room's foreground covers
  them where it covers him (seen in the tube room's floor and pipes).
- **The check** (`tools/emu_checks/soma_buer.py`): Buer owned and equipped, MP 80, Sector 1's west tube room, a step
  right; two bomb blocks (clip value 0x55) put in the room's clipdata in RAM: the floor cell beside the one he stands
  on, and a cell 28 px ahead of him at chest height. R: radius 1, 10, 28, 28 at frames 0, 9, 27, 60; the centre at
  -20 px; the wheels 56 px apart (27.97 to 28.11 px each from the middle); 0x1400 turned in 10 frames facing right;
  MP 71 at frame 143 (Aria 70 to 71 there); both blocks broken (clip 0; the floor one at the bottom of the circle, the
  other as a wheel passes level with the centre); R again: gone 13 frames later. VERIFIED on the vanilla and mars-demo
  bases. Mutation `noblocks` (`SC_MUT_BUER_NO_BLOCKS`): both blocks stay (0x55); fails.
- **RAM** 0x030061C4-0x030061DF (`struct Guard`), **OBJ tiles** 0x86-0x87 and 0xA6-0xA7 (`m3-heroes.md` 6).

Not built: the wheels' damage to station enemies (Aria hurts what they touch; a figure for the balance piece), their
flames and animation, the other blue souls (each needs its own behaviour; the ones placed on the station are Black
Panther, Flying Armor, Giant Bat and Giant Ghost).

## 25. Built: Mandragora's soul on the station, breaking Power Bomb and bomb blocks (2026-11-17)

**Later (2026-11-20, lane O3, `m8-soma-souls.md` 40.1):** it costs 50 MP (the lead), and it ends in Fusion's own
Power Bomb explosion, which hits every sprite on the screen by Fusion's rule; the scream's block pass takes only the
cells an action can change. The text below is the first build's.

The third gate soul (section 4: "Power Bomb blocks: Mandragora Soul"; decision 5: it breaks bomb blocks too, as a
power bomb does). `src/soma/combat.c` (`mandragora_step`), spike `tools/spikes/soma-mode/mandragora.py`, check
`soma-mandragora` and `soma-mandragora-mars-demo`.

- **Aria's Mandragora, read and measured.** `SkillMandragoraUse` (0x0802AD78, read): made 16 px in front of him and
  26 px above his feet, it does not move; its box is 128 x 128 px about it (`sub_08042884(e, 0x7F7FC0C0)`); Aria
  whitens the screen and plays its scream; state 1 lasts its animation, state 2 waits 32 frames, state 3 8 more,
  then it goes. Measured in Dance Hall 03-23 (the spike, maximum MP and MP set to 200, as its cost is over a new
  Soma's 80): MP 200 to 90 (cost 110 from Aria's red soul table; one at a time; multiplier 400), the entity at (-16,
  -26) px from him thrown left, state 1 on frames 0-27, state 2 from 28, state 3 from 61, gone at 70 (VERIFIED).
- **Fusion's power bomb and the blocks** (mf `block.c`, read): `BlockCheckClipdataAction` breaks a bomb block for
  any action whose damage types include the power bomb's, and a Power Bomb block for the power bomb's own action
  (`sBlockWeaknesses`); bomb chains start under it. So the power bomb's action alone gives decision 5.
- **On the station:** UP+B with Mandragora equipped (red byte 38), Aria's cost and limit; it stands where Aria puts
  it; while it screams (its first 28 frames), every fourth frame each cell of its box that holds anything goes
  through Fusion's `ClipdataProcess` with the power bomb's action (CAA_POWER_BOMB), as Fusion's power bomb applies
  its action to the cells its blast covers; gone at frame 70, so the next can be made then. Found on the way:
  `ClipdataProcess` clears the action after each call (mf `clipdata.c`, read), so the action is set before every
  call (the first build set it once and broke only the first block of the box).
- **The check** (`tools/emu_checks/soma_mandragora.py`): Mandragora owned and equipped, maximum MP and MP 200,
  Sector 1's west tube room; a Power Bomb block (0x57) 56 px ahead at chest height and a bomb block (0x55) 72 px above
  him, both inside the box, and a Power Bomb block 100 px ahead, outside it. UP+B: MP 200 to 90; it stands at
  (+16, -26) px; both blocks inside are broken on its first frame, the one outside stays; a second UP+B at frame 40
  makes nothing; gone at frame 69 (Aria 70: the same frame counted from the press). VERIFIED on the vanilla and
  mars-demo bases. Mutation `noblocks` (`SC_MUT_MANDRAGORA_NO_BLOCKS`): all three stay; fails.

Not built (the picture is drawn since section 36, the white flash still not): its picture (Aria draws the plant from several parts and whitens the screen: art work for later; on the
station nothing is seen but the blocks breaking), its sound, its harm to enemies in the box (multiplier 400, the
balance piece). With a new Soma's 80 MP it cannot be used until his maximum MP passes 110 (as in Aria).

## 26. Built: Giant Ghost's soul on the station, his body breaking Screw Attack blocks (2026-11-17)

The fourth gate soul (section 4: "Screw Attack blocks: Giant Ghost Soul"; decision 4: his body breaks them while the
ghost is out). `src/soma/combat.c` (`ghost_body`, in `guard_step` with Buer), spike `tools/spikes/soma-mode/ghost.py`,
check `soma-ghost` and `soma-ghost-mars-demo`.

- **Aria's Giant Ghost, measured** (the spike, Dance Hall 03-23): its record in the blue soul table has the toggle
  flag, as Buer's (+5 = 2); R makes one entity (update 0x0802F96C) that stays at his position, its picture a 32 x
  32 cell centred 16 px above his feet (tiles at vanilla 0x081E09AC, palette 0x0820B62C); MP 80 to 70 by frame 147
  (1 every 12 frames, the blue souls' upkeep, with Aria's ordinary return beside it); R again: gone within 10 frames
  (VERIFIED). What the ghost does to enemies was not read.
- **On the station:** R with Giant Ghost equipped (blue byte 6) and MP over 0 switches it on, R again or 0 MP off, the
  drain as Buer's (section 24). While it is out, twelve points just outside his box (12 x 28 px standing, 14 px high
  crouched or sliding) go through Fusion's `ClipdataProcess` with the Screw Attack's action (CAA_SCREW_ATTACK): three
  on each side, three above his head, three under his feet. So he walks, jumps or drops through Screw Attack blocks
  while it is out, as Samus does while she spins (INFERRED: her collision applies the action at her body's edges;
  not compared point for point).
- **The check** (`tools/emu_checks/soma_ghost.py`): Giant Ghost owned and equipped, MP 80, Sector 1's west tube
  room; two Screw Attack blocks (clip value 0x59) put in the cell column right of his at his body's two heights; R,
  then RIGHT for 40 frames: both broken, he walks on to x 134 (the column ends at 96); MP 72 at frame 143 (Aria 70 to
  71 there: the unit's own 64-frame return may move it by one); R again: off. VERIFIED on the vanilla and mars-demo
  bases. Mutation `noblocks` (`SC_MUT_GHOST_NO_BLOCKS`): the blocks stay and stop him at x 73; fails.

Not built (the picture is drawn since section 35): the ghost's picture (a 32 x 32 cell needs 16 OBJ tiles; which are free on the station beyond Samus's beam
rows was not measured), its leaving (it goes at once on the station), what it does to enemies. On the station
nothing shows that it is out but his MP falling: the picture is the next step for this soul.

## 27. Where the first slice stands (hand-over, 2026-11-17)

Built and checked (sections 10 to 26): the journey, his moves, the mid-air slide, his page (souls, abilities,
weapon, armour, accessory, items, level and experience), experience from station kills, and four gate souls:
Slime (missile blocks), Buer (bomb blocks and chains), Mandragora (Power Bomb and bomb blocks), Giant Ghost (Screw
Attack blocks). Next, in the plan's order:
- **The other gate souls** (section 4): Black Panther (his dash breaks Speed Booster blocks), Flying Armor (float),
  Giant Bat (flight), Skula and Undine (water), Galamoth (heat, cold, lava, acid at Fusion's rates). Each to be read
  and measured in Aria first, as these were.
- **Pictures not yet drawn:** Mandragora (section 25), the Giant Ghost (section 26: needs 16 free OBJ tiles,
  measured first). Buer's flames and the Slime's animation (single frames today).
- **What the souls do to enemies:** Buer's wheels, Mandragora's box, the Giant Ghost (the balance piece, with the
  armour and accessories' figures, section 21, and the experience factor, section 20).
- **The pickups** wait for the lead's approval of the placement table (section 18).
- Aria's LEVEL UP sign on the station (section 20).

## 28. Built: ladders (2026-11-17)

The lead: "Ladders: Allow Soma to climb"; decision 6: a borrowed pose of his. Lane E's first piece of the Opus 5.5
round (`m8-orchestration.md`). `src/soma/soma.c` (`ladder_grab`, `ladder_frame`), `src/soma/soma_gfx.c` (the pose),
spikes `tools/spikes/soma-mode/ladder.py` (Samus and Soma on the same rungs), `ladder_frames.py` (pictures of his
frames), `ladder_reach.py` (which of the station's ladders a plain jump reaches); check `soma-ladder` and
`soma-ladder-mars-demo`.

- **Fusion's ladders, read** (mf `samus.c`, `clipdata.c`, `clipdata_types_tilemap.c`; VERIFIED read). Rungs are clip
  values 0x18 (`CEILING_RUNGS`), 0x19 and 0x1A (`RIGHT_WALL_RUNGS`, `LEFT_WALL_RUNGS`), all solid; their behaviours
  `CEILING_LADDER` and `WALL_LADDER` come back from `ClipdataCheckCurrentAffectingAtPosition` as movement 5 and 3
  (4 is `PREVENTS_CLIMBING_INTO_FROM_LADDER`, clip value 9). Samus catches a wall ladder in the air while holding the
  direction she faces and not rising, nothing solid half a block under her feet, the movement 3 at her hand (31 px
  above her feet, 7.75 px in front: `SamusCheckCollisions`); a ceiling ladder while UP is held and not rising, the
  movement 5 two blocks above her feet, and her feet are then put at the block's top plus 1 1/8 blocks. On a wall
  ladder (`SamusHangingOnVerticalLadder`) UP and DOWN climb; at the top, where her hand finds no rung, she pulls up
  unless the cell prevents it; going down, a hand off the ladder lets go; A lets go only after 20 frames on it and
  only with her facing direction not held, and with the other direction held it is her wall jump. On a ceiling
  ladder (`SamusHangingOnHorizontalLadder`, `SamusMovingOnHorizontalLadder`) the direction moves her along it, never
  past the last rung, and A lets go. Her ladder poses are 0x26-0x2F.
- **Measured for her** (the spike, `HERO=samus`: the soma-life image, New as SAMUS, the Main Deck's docking hall,
  rungs put in its clipdata in RAM: a wall column 15, rows 4-10, the roof above it opened; a ceiling row 6, columns
  13-19; VERIFIED): on the wall 1 px a frame, 24 moving frames and 1 still, up and down; at the top her 23-frame
  pull-up ends on the column at x 247.5, y 63.75 (its top 64); down to the floor she lands (pose 6). On the ceiling
  her feet at y 146.0 (34 px under the rungs' bottom); pressing the way she does not face: 6 still frames (turning
  4, hanging 1, the moving pose's first 1), then 41 moving frames of 1 px and 2 still; she stops at x 319.75, the
  last rung's right edge; A lets go.
- **His frames, chosen from pictures** (`ladder_frames.py` draws every animation of Aria's list for him from the ROM,
  `build/soma-mode/ladder/`): Aria has no climbing frames. Frames 131 and 143 (animation 78) show him with one arm
  raised straight up, fist 34 to 39 px above his feet and 10 px in front of his middle, legs drawn up: a hand on a
  rung above him. He hangs in 131 and climbs or moves along in 131 and 143 by turns every 4 moving frames (her
  ladder frames last 4). On the ceiling ladder his fist overlaps the rung row by 5 px at her hanging height, so her
  height is kept; on the wall he faces the wall, his fist over its edge (VERIFIED by the pictures
  `build/soma-mode/ladder/soma-C-hang.png` and the check's; looked at, a judgement).
- **On the station** (`soma.c`): her rules with her probe points and figures for his body, at the end of his
  ordinary air frame (the grabs) and in place of it while he holds on (`ladder_frame`): no gravity, his side against
  the wall's edge (x 262 against a column at 240-255: his half width is 6 px); UP and DOWN, her 24-and-1 cycle;
  at the top he is put where she ends (x 247.75, y 63.75), crouched, so that Aria's stand-up plays: **instant**, he
  has no pull-up frames (hers takes 23 frames); a floor under him going down lands him; DOWN past the ladder's foot
  lets go; A after 20 frames lets go, with the other direction held it is his jump away (her wall jump), with his
  facing held nothing (as hers). Ceiling: her 6-still turn, 41-and-2 cycle and stop at the last rung; A or DOWN lets
  go (DOWN is his: she aims down with it; the lead's "let go with A or DOWN"). A hit, a freeze, a room load or
  Samus's code taking the body (a pad) ends it. While he holds on B does nothing (she can shoot on ladders; his swing
  has no ladder animation); thrown souls already out fly on. Holding on gives the double jump back (ASSUMED, as the
  ground does). RAM 0x030061E0-0x030061EB (lane E's reserve; `m3-heroes.md` 6).
- **The check** (`tools/emu_checks/soma_ladder.py`, the soma-life image, the same cells as her measurement): wall:
  caught at x 262.0 and still, drawn in 131; up: 24 frames of 1 px, 1 still, 1 px again, frames 131 and 143; on the
  top at (247.75, 63.75), standing; down: 23 (counted from the frame after the first), 1 still, 24, 1 still, landed
  at 175.75; A lets go and he falls. Ceiling: his feet at 146.0, RIGHT: 6 still, 41 of 1 px, 2 still, then on to
  319.75 and stopped; DOWN lets go and he lands. A canary in 0x030061EC-0x030061FF stays. VERIFIED on the vanilla
  and mars-demo bases. Mutation `noladder` (`SOMA_MUT_NO_LADDER`): nothing is caught, every part fails; fails.
- **Which ladders his jump reaches** (`ladder_reach.py`, every room's clipdata; a model of shape only, no ledges or
  platforms: INFERRED). His plain jump lifts his feet 52 px, hers 67 (measured in the docking hall), so a ceiling
  ladder is reached from the floor under it when the rungs' bottom is at most 84 px above it (hers 99). Rungs are in
  55 rooms: of 21 ceiling ladders he reaches 12 from the floor, she 17 (the other five, at 96 px: Sector 1 room 26
  twice, Sector 2 room 42, Sector 3 room 11 twice); of 78 wall-ladder sides he reaches 40 from their floor, she 46.
  The rest are reached from above, from ledges or not from the floor at all. The double jump (Malphas, now at the
  Quarantine Bay by the lead's move) adds about 37 px (INFERRED from its -4.125 px/f), enough for the five.

Built but not run by the check: letting go off a wall ladder's foot in mid-air, the jump away, `PREVENTS_CLIMBING`,
a wall or a ceiling over him while he climbs. Not built: his pull-up frames and its time (built in section 41); B on a ladder; a ladder
in a real room walked to (no hand-over arrival lies in a room with rungs; the check puts them in RAM); water on a
ladder (Fusion halves her climb when slowed: his water rule is a later piece).

## 29. Built: the Giant Bat, his flight (2026-11-17)

The lead moved the Giant Bat to Zazabi's spot (`00-lead-directives.md`, 2026-11-17, evening): his early flight,
because his jump is much shorter than hers. Lane E's second piece of the Opus 5.5 round (`m8-orchestration.md`).
`src/soma/soma.c` (`bat_frame`, `bat_fit`), `src/soma/combat.c` (`guard_step`: R and the upkeep), `src/soma/soma_gfx.c`
(his bat frames); spike `tools/spikes/soma-mode/bat.py`; check `soma-bat` and `soma-bat-mars-demo`.

- **Aria's Giant Bat, read** (cvaos `code_080211F0.s`, VERIFIED read): `SkillGiantBatUse` (0x0802EB84) is the soul's
  entity; each frame it runs the blue souls' upkeep `sub_0802DE5C` (MP every so many frames, the end at 0 MP, and for a
  soul whose record has the toggle flag, +5 bit 1, the end on a new press of R), ends the bat when the player's flags
  hold any of 0x010001A0 (not decoded: ASSUMED a hit among them), clamps his velocities to 4 px a frame on its first
  frame, sets his state byte (+0x0A) to 8 and the flags 0x13260 bit 9 (which `sub_0801B0D8`, his physics, tests) and
  0x131B8 bits 0-1. The flight itself is his own state 8; its code was not read: the rest was measured.
- **Measured** (the spike, the soma-combat lab image, New as Soma, Giant Bat given and equipped, the castle room of
  arrival 0x8001 after a step left; the room's collision read from Aria's own 8 x 8 cells by `sub_08001A00`'s lookup,
  the camera from `bgInfo[1]`; VERIFIED, four runs):
  - its record in the blue soul table: blue byte 2, +4 = 30, +5 = 2 (the toggle flag). Buer's and the Giant Ghost's
    +4 are 5 and their upkeep is 1 MP every 12 frames; the bat's is 1 every 2 frames (80 to 60 in 40 frames), so +4
    reads as MP a second (INFERRED);
  - R: he changes on the press frame and hovers where he was (on the ground or in mid-air: a jump's velocity is
    dropped); no gravity; Aria shows 29 for 10 frames, then 27 still and 28 while a direction is held;
  - UP, DOWN, LEFT, RIGHT: 2 px a frame on that axis, each axis on its own (UP+LEFT, DOWN+RIGHT, UP+RIGHT fly 2 and 2
    a frame: a diagonal is not shortened); an axis no longer driven slows by 0.25 px a frame to rest (2, then 1.75 ...
    0.25: 9 px after the last driven frame); each frame moves by the velocity of the frame before (as his walk);
  - its body: a wall stopped it with its middle 6 px from the face on either side (x 217.25 against a face at 224,
    22.25 against one at 16), a ceiling with its feet row 15 px under it (55 and 55.65 and 55.15 under a ceiling at 40
    on screen), the floor at his own feet row: 13 px wide and 16 px high, so **it passes a gap one block high,
    exactly** (INFERRED from the faces: no such gap was flown through in the castle). While a face stops it the
    velocity reads 0 and 2 by turns;
  - A and B do nothing while he is the bat (with the souls of Aria's easter eggs, B throws: `m8-soma-souls.md` 52);
  - R again (or 0 MP): the press frame flies on (slowing), the next moves once more by the velocity stored, then he is
    still for 5 frames in all (Aria's 30, state byte 8 with +0x0B 2), then himself and falling. Where his own body
    does not fit, Aria puts it lower on that next frame, his top at the ceiling (16 px under one ceiling, 6.25 px
    under another).
- **On the station:** the same. R with the Giant Bat equipped (blue byte 2) and MP over 0 switches it on
  (`guard_step`, as Buer and the Giant Ghost), R again or 0 MP to changing back; 1 MP every 2 frames. While it is on,
  `soma_update` runs `bat_frame` instead of his ordinary frame (as the ladder's): the start ends a slide, back-dash,
  Hippogryph, ladder or swing and drops his velocity; 2 px a frame per axis, the 0.25 px slowing, the previous
  frame's velocity moving him; Aria's body of 13 x 16 px against Fusion's clipdata (`ClipdataProcessForSamus`'s solid
  flag: walls, floors and ceilings, a floor's slope risen onto). Changing back: the next frame moves once more, then
  `bat_fit` puts his standing body where it fits (lower, up to 16 px, until his head is clear), or crouched where
  nothing fits (a gap one block high: ASSUMED, Aria's rule there not seen), then 5 still frames, then his ordinary
  frame. A hit or a freeze ends the flight at once (ASSUMED from the flags above), as does a hand-over to Samus's code
  (pads, elevators: `carried_begin`); a room load does not. His hurt box (Fusion's draw distance) is the bat's 16 px
  while he flies. Drawn from his own animations 29, 27, 28 and 30 (Aria's frames of his own sheet, copied as every
  frame of his): no OBJ tiles and no palette row of its own (VERIFIED by the check's picture: the bat drawn in the
  tube room).
- **The check** (`tools/emu_checks/soma_bat.py`): the Giant Bat owned and equipped, MP 80, Sector 1's west tube room
  (two blocks high), a step right; a wall one block thick put in the clipdata in RAM (clip value 0x10, SOLID) three
  columns right of him from the tube's ceiling down to the row over the floor, which stays open: a gap one block high.
  Walking, he stops at it. R: phase 2 after the 10 changing frames, hovering at his feet row. UP: 2 px a frame, x
  unchanged; let go: 9 px more to rest; DOWN back to the floor; UP+RIGHT: 2 and 2 a frame to the tube's ceiling, which
  stops the bat with its feet row at 127.0 (15 px under the ceiling's face at 112); RIGHT: 2 px a frame, through the
  gap to x 183.75; MP 80 to 28 in 107 frames flown (53 drained, 1 returned); R again: 5 still frames, then standing on
  the floor beyond the wall; R with MP 6, UP: at 0 MP he changes back under the ceiling, is put lower (feet 127 to
  140) and lands. VERIFIED on the vanilla and mars-demo bases. Mutations: `tall` (`SOMA_MUT_BAT_TALL`, the bat's sides
  as high as his standing body): the gap stops it at x 105.75; fails. `stop` (`SOMA_MUT_BAT_STOP`, letting go stops at
  once): 2 px instead of 9 after letting go; fails. Recorded in `build/mut-bat-tall`, `build/mut-bat-stop`.

Not built: what touching an enemy does while he is the bat (Aria's contact rule for the bat not measured: Fusion's
own contact applies to his smaller box); the bat's sound (Aria plays song 0x8F on the change; built in section 38); its time-out when the
soul is unequipped from his page while flying (he is simply himself again, `bat_fit` applied). Not run by the check:
a hit or a pad during flight, changing back inside the gap (the crouched case), a room's door flown through.

## 30. Built: Black Panther, his dash breaking Speed Booster blocks (2026-11-17)

The lead: "Speed Booster blocks: Black Panther Soul" (section 4: his body breaks one while he dashes, as hers does
while she boosts). Lane E's third piece of the Opus 5.5 round (`m8-orchestration.md`). `src/soma/soma.c` (the dash),
`src/soma/combat.c` (`guard_step`: R and the upkeep; `sc_panther_blocks`), `src/soma/soma_gfx.c` (his frames); spike
`tools/spikes/soma-mode/hold_soul.py` (`SOUL=` any held blue soul); check `soma-panther` and `soma-panther-mars-demo`.

- **Aria's Black Panther, read** (cvaos `code_080211F0.s`, VERIFIED read): `SkillBlackPantherUse` (0x0802E3DC) is the
  soul's entity; each frame it runs the blue souls' upkeep `sub_0802DE5C`, sets a sound (song 0x9A) once when the
  player's +0x6D is 3 (not decoded), and ors its own +0x1C into the player flags at 0x13260, which his physics reads.
  The upkeep, for a record without the toggle flag (+5 bit 1 clear, as this soul's +5 = 1), ends the entity on the
  first frame the R binding (0x1339E) is not held. The speed is his own physics', measured.
- **Measured** (the spike, the soma-combat lab image, New as Soma, Black Panther given and equipped, the castle room
  of arrival 0x8001 after a step left; VERIFIED, three runs):
  - its record: blue byte 3, +4 = 2, +5 = 1. MP 80 to 79 on the 30th frame R is held (the entity's own counter from
    the press frame), so +4 reads as MP a second again (the Giant Bat's 30 is 1 every 2 frames: INFERRED, three
    souls agree). At 0 MP the entity goes; it is back on the first frame Aria's own return gives 1 MP while R is still
    held (R held 200 frames with MP 2: on, off at 0, on again at 1): the switch is "R held and MP left", not a press;
  - R with a direction held: the entity is made on the press frame; that frame moves by the walk's stored 1.5, the
    next sets 4 px a frame (and moves 1.5), then 4 a frame (walking 1.5, 1.5, then 4). In the air the same: a dash's
    jump keeps 4 across (the jump itself is the ordinary one, -4.727 after the first frame's gravity), and R with a
    direction pressed in mid-air sets 4 too. Aria shows animation 3 while he dashes, on the ground and in the air;
    turning, 24 (6 frames seen, the length not measured: the run was cut by a jump);
  - R let go, the direction held: two more frames move 4 (the velocity stored), then 1.5;
  - the direction let go (R held or not): the ordinary slide to rest, 0.25 px a frame less (3.75, 3.5 ...), shown in
    25 (the walk's stop) on the ground;
  - what it does to enemies was not measured.
- **On the station:** the same. `guard_step` keeps the soul on while R is held and MP is over 0 (blue byte 3), 1 MP
  every 30 frames held from the frame it came on, off at 0 MP or R let go, on again with MP back. In his ordinary
  frame (`soma_update`, the walk's branch) a direction held while it is on sets 4 px a frame in place of the walk's
  1.5, on the ground and in the air; the slide to rest, the jump and the order of velocity and move are his existing
  ones, so the release figures come out as Aria's without code of their own (VERIFIED by the check). Not while he is
  crouched, swinging (the attack state keeps the walk's speed: ASSUMED, Aria not measured), sliding, back-dashing, on a
  ladder or a bat. **The gate:** on each frame he dashes, before his move, the cells his moved body meets go through
  Fusion's `ClipdataProcess` with the speed booster's action (`CAA_SPEED_BOOST`): three points just outside the side
  he runs to (his head, middle and knees, at his position after this frame's move), three over his head while he
  rises, and three under his feet with the ground's action (`CAA_SPEED_BOOST_GROUND`, which breaks only speed booster
  blocks) while he stands. That is Samus's rule (mf `SamusCheckScrewSpeedboosterAffectingEnvironment`, read: her top
  corners, the moving side's two lower points, her feet with the ground action), with his box; since her collision
  runs after her move she breaks a block in her way before it stops her, and so does he: a dash runs on through Speed
  Booster blocks without a stop (VERIFIED). The ClipdataProcess calls set the action before each call (it clears it).
  Drawn: Aria's 3 while he dashes, the ordinary turn (24) on the ground when he turns, 25 while a dash's speed runs out
  on the ground (`struct Panther` at 0x0300638C tells the drawing). No OBJ tiles, palette row or patch site.
- **The check** (`tools/emu_checks/soma_panther.py`): Black Panther owned and equipped, MP 80, Sector 1's west tube
  room, a step right; two Speed Booster blocks (clip value 0x58, `SPEEDBOOST_BLOCK_NO_REFORM`) put in the clipdata in
  RAM two columns right of him at his body's two heights. Walking RIGHT (1.5 px a frame) he stops at x 89.75 and they
  stay. R+RIGHT: on from the press frame; steps 0, 0, then 4 px a frame unbroken through the blocks (both broken) to
  x 209.75; drawn in 3; MP 80 to 79 on the 30th frame. R let go, RIGHT held: 4, 4, then 1.5. R+LEFT: 24 (the turn),
  then 3; nothing held: -4, -3.75, -3.5 ... to rest, drawn in 25 throughout. A canary over 0x03006390-0x030063FF stays.
  VERIFIED on the vanilla and mars-demo bases. Mutations: `noblocks` (`SOMA_MUT_PANTHER_NO_BLOCKS`): the blocks stay
  and stop him at x 89.75; fails. `slow` (`SOMA_MUT_PANTHER_SLOW`, the dash at the walk's speed): 1.5 a frame; fails.
  Recorded in `build/mut-panther-noblocks`, `build/mut-panther-slow`.

Not built: the dash's sound (Aria's song 0x9A, when the player's +0x6D is 3, not decoded; built in section 38) and whatever Aria's flag
+0x1C does besides the speed (afterimages were not seen in the frames looked at); its harm to enemies. Not run by the
check: blocks in the floor under a dash or over a dashing jump, a dash in the air, the reforming kind (0x6B,
`SPEEDBOOST_BLOCK_REFORM`, reformed by Fusion's own timer with Samus's position, which is his). The shafts only a
shinespark climbs (section 4) still need flight or Hippogryph.

## 31. Built: Flying Armor, his float (2026-11-17)

Section 3.1: Flying Armor (blue) at the Sector 3 data room's spot, for gaps. Lane E's fourth piece of the Opus 5.5
round. `src/soma/soma.c` (the fall), `src/soma/combat.c` (`guard_step`: R and the upkeep); spike
`tools/spikes/soma-mode/hold_soul.py` (`SOUL="Flying Armor"`); check `soma-float` and `soma-float-mars-demo`.

- **Aria's Flying Armor, read** (cvaos, VERIFIED read): `SkillFlyingArmorUse` (0x0802E23C) runs the blue souls'
  upkeep, draws its own picture (a sprite set at vanilla 0x0825E08C, 0x0825E914, 0x0825EAC4), makes a small entity
  every 4 frames about his body (`sub_08045B44`: its particles) and each frame sets bit 8 of the player flags at
  0x13260. His fall's frame (`sub_0801938C`, the code before the gravity `sub_08018020`) reads that bit: **while it is
  up and his vertical speed is over 0x2800 (0.15625 px a frame), 0x2800 is taken off the speed**; then the frame's
  ordinary gravity runs. So a rise is untouched, and a fall gains 0.1016 + 0.0625 - 0.15625 = 1/128 px a frame once
  his fall's second acceleration (section 11's `MV.ay`) is at its top.
- **Measured** (the spike, the soma-combat lab image, the castle room of arrival 0x8001; VERIFIED, three runs): its
  record: blue byte 1, +4 = 5, +5 = 1 (held, as Black Panther: on while R is held, also on the ground). 1 MP every 12
  frames held, on the ground too (80 to 79 on the 12th frame). From a fall at 0.539 px a frame with R pressed: 0.656
  (that frame falls as ever: the entity sets the flag after his physics), 0.633, 0.625, 0.633, then 1/128 more a frame
  (0.961 when he lands 46 frames on; the plain fall from that height lands in about 20). With R held through a whole
  jump the rise is the ordinary one; near the top the speed hovers about 0.125 to 0.34 (the subtraction and the
  faster rising gravity under 0.125 take turns) and then grows by 1/128. R let go: +0.164 a frame again at once. The
  direction keys move him at the walk's 1.5 in the air, as ever. Animations: his ordinary fall (12): the float has no
  pose of his own; the armour's picture is the entity's.
- **On the station:** `guard_step` keeps the soul on while R is held and MP is over 0 (blue byte 1, the same held
  rule as Black Panther, section 30), 1 MP every 12 frames held. `soma_update` reads it as it stood after the last
  frame (Aria's one-frame lag) and, before the gravity of an ordinary frame, takes 0.15625 px a frame off a fall
  faster than that (`FLOAT_LIFT`), as Aria's code does; everything else is his existing fall. Not on a ladder or in
  the bat (their frames skip the ordinary one). No RAM of its own (the `struct Guard` at 0x030061C4), no OBJ tiles,
  palette row or patch site.
- **The check** (`tools/emu_checks/soma_float.py`, the Main Deck's docking hall, arrival 0x0002, his feet put on its
  floor): two jumps, A held 14 frames then nothing for 14 (his fall's second acceleration at its top). Plain: the fall
  speed grows by 168/1024 px a frame to the floor, landing 16 frames after the frame R would be pressed; with R: on
  from the press frame, that frame +168, then +8 (1/128 px) every frame to the floor, landing 28 frames after; MP
  drained on the 12th and 24th frames held. VERIFIED on the vanilla and mars-demo bases. Mutation `none`
  (`SOMA_MUT_FLOAT_NONE`, nothing taken off): +168 every frame, lands at 16; fails. Recorded in
  `build/mut-float-none`. The transition frames of the measurement (0.633, 0.625 ...) depend on the phase of the
  second acceleration, which the check's jump does not reproduce exactly (Aria's spike bumped its head on the castle
  room's ceiling at the jump's top); the rule that makes them is the code read above (INFERRED to give the same
  figures from the same state).

Not built (the picture is drawn since section 37): the armour's picture and its particles (Aria's own sprite set: OBJ tiles and a palette row, not measured
free on the station), what it does to enemies, its sound. Not run by the check: R held through a jump's rise, a long
fall (Aria's terminal speed under the float not measured; his `FALL_MAX` is ASSUMED), the float on a hit. How far
it carries him across the station's gaps was not counted (the generator's order assumes it with Hippogryph).

## 32. Built: water (Skula, Undine) (2026-11-17)

The lead's rule (`00-lead-directives.md`, 2026-11-17): "Let's have Soma sink and move slowly by default (match Aria
skula movement), and then after he equips skula on the castle, then he can move in the water unaffected like gravity
suit"; section 4's row: Undine lets him walk on the surface, as in Aria. Lane E's fifth piece of the Opus 5.5 round
(`m8-orchestration.md`). `src/soma/soma.c` (the rule, Undine's surface, `struct Water`), `src/soma/combat.c`
(`sc_resolve`: the yellow soul and Galamoth from his record); spike `tools/spikes/soma-mode/water.py`; check
`soma-water` and `soma-water-mars-demo`.

- **Where Aria's water was measured** (VERIFIED, the spike): the soma-combat lab image, New as Soma, a hand-over to
  arrival 0x8022 (the transition room 07-38's left end; the probe's castle ids count from 1, so 0x8022 is
  `crossings/aria.json`'s 34th arrival), then RIGHT into the Underground Reservoir's room 07-04, whose pool he walks
  into from the ledge at x 72. The room's fish (update pointers at combined 0x088CB855, and the column at 0x088B3F41
  and 0x088B3AED) hit him and spoil a run; the spike's `KILL=` moves them below the room every frame. The yellow soul
  is given and equipped in the player block (+0x0F; inventory +0x112). Aria's yellow records (vanilla 0x080E1B08, 12
  bytes each, read): Undine sets player flag 0x4000, Skula 0x8000 (`Skill_Undine_Skula_..._Use`, cvaos 0x08032204,
  ors the record's +8 into 0x13260).
- **Aria with Skula** (VERIFIED, three runs, fish away): walking under water 1.5 px a frame, as on land; a jump from
  the pool's floor -4.7266 and +0.2266 a frame while A is held, as on land; the frame his body enters the water (the
  player entity's +0x10 bit 24 comes on) a fall is quartered and his fall's second acceleration (+0x54) starts again
  from 0: 2.8438 became 0.8125 = 2.8438 / 4 + 0.1016; then the ordinary fall (+0.1172, +0.1328 ... +0.1641) until his
  head is under (bit 22 on, about 26 px below the surface), from then +1/128 px a frame (2.3594, 2.3672, 2.3750 ...,
  2.98 when he reached the floor 80 frames on): 0.15625 taken off before the gravity, the Flying Armor's rule
  (section 31). The rise of a jump under water is untouched; at its top the same rule takes over (0.2109, 0.1719,
  0.1484, 0.1719 ... then +1/128). The code read agrees in part (cvaos `sub_08014A04`, 0x08015154-0x08015190: on the
  frame bit 24 comes on, if the speed is over 0 and flag 0x8000 is up, the speed is shifted right by 2 and +0x54 is
  cleared; the water probe is `sub_08001F3C` at 5 px either side of his middle, 8 px above his feet, VERIFIED read);
  where bit 22 and the subtraction are made was not read: the 26 px is INFERRED from the positions (the probe 8 px up
  came on at feet 186.0, the surface's first row 176; bit 22 at feet 203.1, not at 200.7).
- **Aria with Undine** (VERIFIED, one run): walking off the ledge he falls 16 px and lands on the water's surface
  (feet on row 175, the surface's first water row 176, INFERRED from the entry above), +0x10 bit 12 on; walks on it at
  1.5; DOWN crouches (animation 9) and he stays on it; a jump from it is the ordinary one and he lands on it again.
- **Aria with no yellow soul** (seen once, not measured further): he swims at the surface (animation 40). Not used:
  the lead's rule replaces it on the station.
- **On the station.** Fusion marks its liquids itself (mf `ClipdataCheckCurrentAffectingAtPosition`, read): a block
  with the water behaviour, or the room's damaging effect below its effect line (water 1, lava 2 and 3, acid 4).
  Every ordinary frame, where his fall starts (his position after the last frame's move, as Aria's probes read it), he
  probes 5 px either side of his middle 8 px above his feet and his middle 26 px above them. Unless Skula is equipped:
  the frame the low probe first finds a liquid, a fall is quartered and `MV.ay` set to 0; while the head probe finds
  one, a fall faster than 0.15625 px a frame loses that much before the gravity (once, not twice with Flying Armor:
  ASSUMED, Aria not tried with both). The walk, the jump and everything else are his own (Aria's are the same in
  water). **Reading:** the rule applies in lava and acid too, since Fusion slows Samus in all three liquids unless she
  has the Gravity Suit (mf `SamusUpdatePhysics`, read) and Skula is that suit to him; the lead named water only.
  **Undine:** a falling body whose feet row was out of water and whose next floor row is water under any of his three
  columns lands on the surface (feet on the last row above the water), as on ground: his landing sound, a sword
  swing's end, the ground's state, so he walks, crouches, slides and jumps there. Water only, not lava or acid.
  **Not here:** on a ladder or as the Giant Bat (their frames skip the ordinary one); the splash sound (Aria plays it
  when he enters faster than 1.5 px a frame: `sub_0803319C(0)`, not built); Fusion halves Samus's climb in water
  (`m8-soma-mode.md` 28), not his. `struct Water` at 0x03006390-0x03006397 (lane E's reserve): the yellow soul and
  Galamoth read from his record by `sc_resolve` (at the arrival and after his page changes them), the two probes'
  last state, on the surface, counters. No OBJ tiles, palette row or patch site.
- **The check** (`tools/emu_checks/soma_water.py`): three sessions (no yellow soul, Skula, Undine in his record), the
  Main Deck's docking hall (arrival 0x0002). A walk and a fall from 60 px above the floor in the dry room; then the
  room is given water 40 px deep in RAM (`gCurrentRoomEntry` +1 `bg0Prop`, +0x12 `effectY`, +0x14 `damagingEffect`
  1, and `gEffectYPosition`) and the same again. No yellow soul: life.c reads water at his feet; the walk is the dry
  one (1.5 px a frame); the fall is the dry one until the entry, where 3080 became 874 (= 3080 / 4 + 104, the rule
  that turns Aria's 2912 into 832), then +120, +136, +152, +168 ... and +8 a frame (1/128 px) for the last six frames
  to the floor; he lands 9 frames later (39 against 30). Skula: walk and fall the dry ones to the frame, nothing
  quartered. Undine: the fall ends on the row above the effect line and he stays there 30 frames; on it he walks at
  1.5 px a frame and crouches with DOWN on the same row. VERIFIED on the vanilla and mars-demo bases. Mutations:
  `none` (`SOMA_MUT_WATER_NONE`, water does nothing): the no-soul session fails (no entry, the dry landing);
  `undine` (`SOMA_MUT_UNDINE_NONE`, the surface no floor): the Undine session fails (he sinks to the floor). Recorded
  in `build/mut-water-none`, `build/mut-water-undine`.

Not run by the check: a real water room of the station (Sector 4's; the room entry's effect was poked in a dry room,
which is how those rooms mark it: INFERRED to behave the same), a water block (the clipdata behaviour), lava or acid
as liquids, Undine over a pool narrower than his body, a soul changed on his page while he is in water.

## 33. Built: Galamoth and the room's damage at Fusion's rates (2026-11-17)

The lead (`00-lead-directives.md`, 2026-11-17): "Galamoth alone: Immune to hot rooms, cold rooms, partial damage
reduction from lava and acid. Galamoth plus Skula: Immune to hot rooms, cold rooms, and lava. Large damage reduction
from acid"; then "Yes, Fusion's rates": Galamoth is the Varia Suit to him, Galamoth with Skula the Gravity Suit. Lane
E's sixth piece. `src/soma/life.c` (`hazard_step`, `protection`), `src/soma/combat.c` (`sc_resolve` reads Galamoth and
the yellow soul into `struct Water`, section 32); check `soma-hazard` and `soma-hazard-mars-demo`.

- **Fusion's rule, read** (mf `SamusHazardDamage`, VERIFIED read): a timer counts every frame he is in a hazard and
  hurts when it passes N (`CONVERT_SECONDS`), then restarts; out of every hazard it is cleared. No suit: acid every
  frame, lava every 3rd (N 2), heat and cold every 10th (N 9), the knockback cold every 4th (N 3) with a push every
  1.45 s; Varia: acid every 2nd (N 1), lava every 5th (N 4), heat and both colds nothing; Gravity: acid every 4th
  (N 3), nothing else. Water is not a hazard there. The rates without protection were already life.c's (`m4-soma-life.md`
  5); Galamoth and Skula now pick the Varia and Gravity rows. **Reading:** Skula alone protects from nothing (Fusion's
  Gravity Suit always comes with the Varia's; the lead named the two together); Galamoth counts when owned and
  switched on in his record, as hero.c reads his other ability souls. Each tick costs him `SOMA_HAZARD_HP` (3) as
  before; no RAM, tile, palette row or patch site of its own (Galamoth and the yellow soul are `struct Water` +1 and
  +0, section 32).
- **MARS differs for Samus** (ref/mars-fusion-asm `src/nonlinear/split-suits.s`, VERIFIED read and measured by the
  check): MARS rewrites `SamusHazardDamage` with damage a second from a table and the Varia Suit's 0.4 of it, acid
  under the Gravity Suit as under the Varia. Measured in 60 frames on the mars-demo base: no suit as vanilla (lava 20,
  acid 60, heat 6, cold 6, knockback cold 15); Varia lava 8, acid 24; Gravity acid 24. Soma keeps vanilla Fusion's
  rates on every base, as the lead confirmed them; whether he should follow MARS's in the MARS-based playtest image is
  a question for the lead.
- **The check** (`tools/emu_checks/soma_hazard.py`): the Main Deck's docking hall, the room entry's damaging effect and
  effect line poked in RAM for each of lava, acid, heat (effect 3 with its line below him), cold and the knockback
  cold, 60 frames each, his HP put back to 300 first. Soma in four sessions (nothing; Skula alone; Galamoth;
  Galamoth and Skula in his record), Samus in three (her suit byte poked: none, Varia, Varia and Gravity). VERIFIED,
  vanilla base, ticks in 60 frames: Soma with nothing and with Skula alone lava 20, acid 60, heat 6, cold 6,
  knockback cold 15 (Samus with no suit the same); with Galamoth lava 12, acid 30, the rest 0 (Samus with Varia the
  same); with both lava 0, acid 15, the rest 0 (Samus with Gravity the same); 3 HP a tick; life.c saw each hazard.
  mars-demo: his figures the same, hers MARS's (above, recorded, not compared). Mutations: `nogalamoth`
  (`SOMA_MUT_HAZARD_NO_GALAMOTH`): Galamoth's sessions tick as with nothing; fails. `noskula`
  (`SOMA_MUT_HAZARD_NO_SKULA`): Galamoth with Skula ticks as Galamoth alone; fails. Recorded in
  `build/mut-hazard-nogalamoth`, `build/mut-hazard-noskula`.

Not run by the check: a real heated, cold, lava or acid room of the station (the effect was poked into the docking
hall: INFERRED the same, since Fusion reads it from the same bytes), the knockback cold's push (88 frames; the check
runs 60), lava and acid as liquids he moves in (section 32 applies the water rule there; not measured), Galamoth
switched off on his page.

## 34. Integration of round 1: the pickups and the bosses merged (2026-11-17)

Lanes P and B of `m8-orchestration.md` were merged into `m1/crossing-prototype` with `git merge --no-ff`
(`soma/pickups` at 79a045b, then `soma/bosses` at 9eff6ef). Their write-ups are `m8-soma-pickups.md` (the placement of
section 18 as `seeds/soma-pickups.json` with the lead's two moves, the build option, the tank, ability and event spots)
and `m8-soma-bosses.md` (the pads, the story's first rooms walked, Arachnus measured, the Charge Core-X and Zazabi
fought). Section 7's "no boss has been fought as Soma" is no longer true: see `m8-soma-bosses.md` 7.

- The only conflicts were the two blocks appended at the end of `src/soma/patches.json` and `symbols.txt`; both lanes'
  blocks are kept (VERIFIED, the file read after the merge). Lane B's hooks in `soma.c` (`swing_hit`) and `combat.c`
  (`spear_hits`) merged with lane E's work without a conflict.
- No patch site is claimed twice: the 75 sites of `src/*/patches.json` sorted by engine and address do not overlap
  (VERIFIED, a script over the files; the test-hook prototypes overlap the units as before and are never built
  together with them). The RAM rows of both lanes are in `m3-heroes.md` 6 (lane P 0x03006400-0x0300647F, lane B
  0x03006480-0x03006489), inside their reserves and apart from lane E's (VERIFIED by reading the structs).
- The `samus-mode` and `soma-mode` checks now build their image with `soma_pickups`, as `make samus-mode` does, so the
  check's image is the playtest image (VERIFIED: the same SHA-1).
- `make test JOBS=10`: 187 unit tests, 191 emulator checks, all PASS, none skipped (VERIFIED, run after the merges).
- **The Quarantine Bay** is Main Deck room 71, not room 7 as the directives' Reading said (`m8-soma-pickups.md`,
  VERIFIED there from mf `location_text.c`), and at a new game in the playtest image its clipdata has no tank at the
  spot, so Double Jump (Malphas) placed there cannot be taken at the start (VERIFIED by lane P, `m8-soma-pickups.md`
  11). This waits for the lead.

## 35. Built: the Giant Ghost's picture (2026-11-17, lane E round 2)

Section 26 left the ghost undrawn: on the station only his MP showed it was out. `src/soma/combat.c` (`ghost_draw`,
`sc_draw_front`, the tiles in `sc_transfer`), `src/soma/soma_gfx.c` (one call before his body); spike
`tools/spikes/soma-mode/ghost_frames.py` (`FACE=right` for the other facing); check `soma-pictures` (part G) and
`soma-pictures-mars-demo`.

- **Aria's ghost, read and measured.** `Skill_Witch_GiantGhost_Use` (0x0802F96C, cvaos `code_080211F0.s`, read) is
  the Witch's and the Giant Ghost's: for the ghost it loads its tiles (vanilla 0x081E0968, a 4-byte header, then a
  sheet 16 tiles wide), its palette (0x0820B628, header, colours from 0x0820B62C) into OBJ row 3 and its animation set
  (0x08237464), plays animation 1, and each frame copies his position and his facing (+0x58 bit 6) and scales its
  picture by +0x28: up 0x2000 a frame from 0 while it comes out, down 0x2000 a frame after R or 0 MP, then deletes
  itself (`sub_0803E058` builds the matrix). Measured (the spike, the castle room of arrival 0x8001, both facings;
  VERIFIED): one 32 x 32 entry, always the same cell (the tiles at 0x081E09AC + 0x20 a column + 0x200 a row), in front
  of his body (a lower OAM index); on the screen frame after the press nothing, then 8 frames of an affine entry
  scaled 1/8 ... 8/8 (matrix 2048 / k, negative when he faces left), its top 29, 27, 26, 24, 22, 21, 19, 18 px below
  his body part's top (his body's 64 x 64 cell) and 15 to 17 px right of its left; then a plain entry at (16, 15), its
  bottom at his feet, its flip against his facing changing every 3 frames with a 1 px step (facing right: (16, unflipped)
  and (17, flipped); left: (16, flipped) and (15, unflipped)); after R again, on the press frame still plain, then 7
  frames shrinking 7/8 ... 1/8 the same way and one frame at almost nothing; gone the frame after. Its OBJ mode is 0
  (opaque). No other entry of his but his body is drawn.
- **On the station:** the same picture from OBJ tiles 0x88-0x8B/0xA8-0xAB (the cell's top half) and 0x8C-0x8F/0xAC-0xAF
  (its bottom half), drawn as two 32 x 16 entries (the station's OBJ VRAM is 2D, 32 tiles a row, and lane E holds two
  of its rows: `m8-orchestration.md` 8); copied from the Aria half every VBlank while it shows. While it grows and
  shrinks the two halves share one OAM matrix (25: the spears have 26 to 31; mf `sprite.c`, read, gives a rotating sprite
  the matrix numbered by its own `slot` variable and uses 4 to 7 and 28 to 31 for its other kinds; 25 is ASSUMED free
  as 26 to 31 were, no rotating sprite having been seen in the rooms he was checked in),
  each placed where its half of the scaled picture lies. Its colours go to OBJ row 2 as Buer's do (a thrown red soul's
  win while one is out: ASSUMED rare). The frame count is `struct Pic` +0 (frames out) and +1 (frames of leaving left),
  in `guard_step`. The body's Screw Attack points (section 26) still stop on the frame of R, as before.
- **The check** (`tools/emu_checks/soma_pictures.py`, part G; Sector 1's west tube room, facing right): R, 120 frames,
  R, 30 frames; each frame the hardware OAM: the ghost's entries against his body's entry, their scale, flip and
  place, compared with Aria's of the same frame from the press: equal on all 150 frames (x within Aria's own 1 px
  jitter while it grows and shrinks; the frame where Aria shows it at almost nothing is not compared). Its 16 tiles in
  VRAM are Aria's cell (read from the user's ROM at check time) and row 2 holds its palette. VERIFIED on the vanilla
  and mars-demo bases. Mutation `noghost` (`SC_MUT_NO_GHOST_PIC`): no ghost drawn; fails on 127 frames (recorded in
  `build/mut-pictures-noghost`).
- **Free tiles, measured:** every frame of the check's three parts (about 300 frames in the tube room), no OAM entry of
  anyone else used tiles 0x88-0x99 or 0xA8-0xB9 (VERIFIED). Fusion itself writes Samus's beam graphics into columns
  0-19 of these two rows and her missiles into 28-31 when it loads her weapons (mf `projectile.c`
  `ProjectileLoadBeamGraphics`, read: on a game load and after the pause screen), which is why the unit copies its
  cells every frame they show rather than once. **Samus untouched:** the check's second session (New with SAMUS, the
  same room, B four times) draws her beam from her rows and finds none of the souls' tiles in 0x88-0x99/0xA8-0xB9
  (VERIFIED): nothing of this runs while she is the hero (`sa_hero_transfer` returns through Fusion's own routine).

Not built: what the ghost does to enemies (its own entity in Aria with a box, `sub_08042884(e, 0x2830D8E8)`: the
balance piece), its sound (song 0x8D on its coming out, read).

## 36. Built: Mandragora's picture (2026-11-17, lane E round 2)

Section 25 left the plant undrawn. `src/soma/combat.c` (`md_draw`, `md_transfer`, the table `MD_PIC`); spike
`tools/spikes/soma-mode/mandragora_frames.py` (`FACE=right`); check `soma-pictures` (part M).

- **Aria's plant, read and measured.** `SkillMandragoraUse` (0x0802AD78, read) takes its graphics from the red souls'
  graphics table (vanilla 0x080E13BC + 0x12C: the tiles 0x081D8928, a 4-byte header then a 16 x 4 tile sheet; the
  palette 0x0820B3E8, colours from 0x0820B3EC, into OBJ row 2; the animation set 0x08234BB4), plays animation 0 while
  it screams and animation 1 after; every fourth frame it makes a small entity 24 px from it at a random angle
  (`sub_08045CEC`: its particles), and it fades every palette from white back to normal over 24 frames
  (`sub_0803D18C` and `sub_0803CDF0` with 31, 31, 31, 24 frames). Measured (thrown left and right; VERIFIED): behind
  him (higher OAM indices), all entries semi-transparent (OBJ mode 1), centred on the entity: a 16 px stalk of two
  8 x 16 cells side by side, mirrored (sheet (2, 8) below, (2, 9) above; the two 1 px together or apart by turns),
  and from the 10th frame a leaf cell four times, mirrored about the centre: 16 x 16 cells for frames 10 to 18 and
  21 to 26 ((2, 10), (0, 10), (0, 8)), 32 x 32 cells from frame 19 ((0, 4), (0, 0), and (0, 12) of which only two
  diagonal quarters show by turns); from frame 27 a loop of 10 frames; frames 63 to 70 blink (shown on even frames);
  nothing after 70. Thrown right, the whole is mirrored (the two diagonals swap). The table `MD_PIC` is this
  measurement frame by frame (72 frames).
- **On the station:** the same entries from OBJ tiles 0x90-0x97/0xB0-0xB7 (the frame's leaf cell; a 32 x 32 leaf as two
  32 x 16 halves, flipped halves swapped when it is upside down) and 0x98-0x99/0xB8-0xB9 (the stalk), the cell of the
  frame copied every VBlank, its colours in OBJ row 2 (a thrown soul's row). Drawn opaque: Aria's semi-transparency
  would blend by whatever BLDCNT the station's room holds (rooms set it for their own effects), so it is left out
  (a difference in look). Its life on the station is now 71 frames (was 70) so that its last picture is on screen
  70 frames after the press, as in Aria (`soma-mandragora` allows 68 to 71). **Not built: the white flash** (Fusion
  has no cheap way: a brightness flash needs BLDCNT, which the room owns; Fusion's power bomb has no flash of its own,
  mf `power_bomb_explosion.c` read) and the particles.
- **The check** (part M; he turns left, UP+B, 80 frames): each frame the stalk's phase, the leaf's kind and its
  quarters read back from the hardware OAM, and the leaf's tiles in VRAM, compared with Aria's of the same frame: equal
  on all 80 (VERIFIED, vanilla and mars-demo). Mutation `nomandragora` (`SC_MUT_NO_MD_PIC`): fails on 66 frames
  (`build/mut-pictures-nomandragora`).

## 37. Built: Flying Armor's picture (2026-11-17, lane E round 2)

Section 31 left the armour undrawn. `src/soma/combat.c` (`armor_draw`, `armor_cell`); spike
`tools/spikes/soma-mode/armor_frames.py` (`FACE=right`); check `soma-pictures` (part A).

- **Aria's armour, read and measured.** `SkillFlyingArmorUse` (0x0802E23C, read): its tiles 0x0825E08C (a 4-byte header
  then the sheet), its palette 0x0825E914 (colours from 0x0825E918) into OBJ row 3, animation 0 of the set 0x0825EAC4;
  each frame his position and facing. Measured (R held 60 frames standing, both facings; VERIFIED): one 32 x 32 entry in
  front of him, opaque; nothing on the screen frame after the press, then the sheet's first cell (columns 0-3) for 10
  frames and its second (columns 4-7) for 10, by turns, to the frame R is let go; its top-left 28 px right of his body
  part's left and mirrored when he faces left, 4 px right and unmirrored when he faces right; 1 px above his body
  part's top with the first cell, 2 px with the second. Its particles (`sub_08045B44` every fourth frame) are other
  entities and not drawn here.
- **On the station:** from the ghost's OBJ tiles (one blue soul at a time), two 32 x 16 entries, the cell of the frame
  copied every VBlank, its colours in row 2; the frame count is `struct Pic` +0, counted in `guard_step`'s held-soul
  branch.
- **The check** (part A; the blue soul in `struct Guard` set to Flying Armor in place of the ghost, facing left, R held
  60 frames): place, flip, cell and tiles equal to Aria's on all 70 frames, gone from frame 61 (VERIFIED, vanilla and
  mars-demo). Mutation `noarmor` (`SC_MUT_NO_ARMOR_PIC`): fails on 60 frames (`build/mut-pictures-noarmor`).

**Taken by sections 35 to 37** (`m3-heroes.md` 6): IWRAM 0x030061EC-0x030061F3 (`struct Pic`: +0 frames out, +1
leaving, +2 u16 ghost or armour frames drawn, +4 u16 Mandragora frames drawn, +6 the leaf cell for the VBlank's copy,
+7 its facing; `soma-ladder`'s canary now covers 0x030061F4-0x030061FF only); OBJ tiles 0x88-0x99 and 0xA8-0xB9; OAM
matrix 25; OBJ row 2 shared as before. Free in lane E's tile rows: 0x9A-0x9F and 0xBA-0xBF (the missiles' 0x9C-0x9F
and 0xBC-0xBF are Fusion's to write when it loads her weapons).

Compared by eye (screenshots `build/test/soma-pictures/G-040.png`, `M-30.png`, `A-015.png` against the spikes' under
`build/soma-combat/`): the same shapes and colours; on the station the tube room's foreground covers the pictures
where it covers him (the same priority as his body), and the plant lacks Aria's transparency and white flash.

## 38. Built: the Giant Bat's and Black Panther's sounds (2026-11-17, lane E round 2)

Sections 29 and 30 left both silent. `src/soma/sound.c` (`SOMA_SND_BAT`, `SOMA_SND_DASH`), two calls in
`src/soma/soma.c`; spike `tools/spikes/soma-mode/sound_probe.py` (`SOUL=`, a key script); check `soma-sounds` and
`soma-sounds-mars-demo`.

- **Aria, read and measured.** Both are one-track songs of music player 4 (his movement sounds; read from the song table
  by `tools/spikes/hero-sound/aria_players.py`): 143 (0x8F, priority 50) and 154 (0x9A, 55). `SkillBlackPantherUse`
  (0x0802E3DC, read) plays 154 when the player's +0x6D is 3 and its own +0xB is clear, sets +0xB, and clears it again on
  any frame +0x6D is not 3: once each time that state begins. Measured (the spike, the castle room of arrival 0x8001;
  VERIFIED): R with the Giant Bat: 143's header on player 4 the frame after the press, nothing as he changes back.
  Black Panther: LEFT with R from standing: 154 the frame after the press, once through a 20-frame dash; a 6-frame
  dash begun with a turn: none; one begun with a turn and held: 154 12 frames after the press. So +0x6D = 3 is his
  dash, entered once a turn is over (INFERRED from those three).
- **On the station:** the bat's change (`bat_frame`'s first frame) plays 143; a frame whose walk is a dash after one
  that was not (`PAN.dash` of the frame before) asks for 154, started at the beginning of the next frame (the unit's
  delayed-sound slot, as his hurt voice), which is the frame Aria starts it. Both through Fusion's track group 2 (her
  movement group), as his other movement sounds (`m4-sound.md`).
- **The check** (`tools/emu_checks/soma_sounds.py`; Sector 1's west tube room): per frame sound.c's last id and its
  header copy and Fusion's group 2 header and status. R with the Giant Bat: 143 started once, on frame 1 from the
  press, its Aria header copied and group 2 playing the copy; R again: nothing. Black Panther (poked into `struct
  Guard` +1), R held 10 frames, then RIGHT: 154 once, on frame 11 (the frame after the dash's first). VERIFIED on the
  vanilla and mars-demo bases. Mutation `none` (`SOMA_SND_MUT_SOULS`): neither starts; fails
  (`build/mut-sounds-none`).

Not built: a turn holding the dash state off as in Aria (the station's dash after a turn was not compared), the
splash, the ghost's (0x8D) and Mandragora's (0xDF) sounds.
**Round 3 (2026-11-18):** the ghost's and Mandragora's sounds are built (`m8-soma-engine-r3.md` 7).

## 39. Built: the Slime's animation and trail (2026-11-17, lane E round 2)

Section 23 drew the Slime as one picture: its head and one more cell at a fixed offset. `src/soma/combat.c` (the
Slime's branch of `sc_draw`, `trail_begin`, `trail_push`, its cells in `sc_transfer`); spike
`tools/spikes/soma-mode/slime_frames.py`; check `soma-pictures` (part S).

- **Aria's Slime, measured** (the spike, thrown left in the castle room of arrival 0x8001; VERIFIED): palette row 2,
  all 8 x 8 entries, flipped when thrown left. Its head is the sheet's cell (0, 0) for screen frames 1 to 10 from the
  press and (0, 1) for 11 to 20, by turns (its animation's two entries of 10 frames; the entity's +0x6E), 4 px left of
  and above its place. Behind it a trail of 8 cells, each exactly at the head's screen place of 1, 2, ... 8 frames
  before (compared over frames 12 to 52: equal to the pixel), the cells (1, 0) for the newest two, (1, 1), (2, 0),
  (2, 1) for each next two (smaller and smaller); in the first 9 frames one of the 8 is missing on each frame and the
  rest sit at the head's first place. Section 23's "second entry at (-1, -5)" was the trail's newest cell. The sheet
  is the one section 23 found (vanilla 0x0825F31C, rows 0x200 apart).
- **On the station:** the head from OBJ tiles 0x84 and 0x85 (its two cells), the trail from 0xA4, 0xA5, 0x9A and 0xBA,
  copied while a Slime is out; the head's places of the last 8 frames are kept for at most two Slimes (Aria's limit)
  in `struct Trail` (IWRAM 0x03006398-0x030063DB, lane E's reserve: the spear each belongs to, then 8 world places
  each), filled with the first place when it is thrown; 8 trail cells from the first frame (Aria shows 7 in its first
  9 frames: not copied).
- **The check** (part S; the red soul in `struct Cmb` set to the Slime, MP 200, thrown right): nothing on the press
  frame; the head's cell by the 10-frame turns, unflipped; from frame 10 the 8 trail cells in order exactly at the
  head's places of the 8 frames before, before that at least 7 at its earlier places; the 6 tiles equal the sheet's
  cells. VERIFIED on the vanilla and mars-demo bases. Mutation `notrail` (`SC_MUT_SLIME_NO_TRAIL`): fails on 59 frames
  (`build/mut-pictures-notrail`). `soma-panther`'s canary now covers 0x030063DC-0x030063FF.

Compared by eye: `build/test/soma-pictures/S-020.png` (a green blob trailing smaller drops, as Aria's). Free in lane
E's tile rows after this: 0x9B-0x9F and 0xBB-0xBF (0x9C-0x9F and 0xBC-0xBF are rewritten by Fusion with her missiles
when it loads her weapons).

## 40. Built: Buer's wheels turning and their flames (2026-11-17, lane E round 2)

Section 24 drew each wheel as one still cell and no flames. `src/soma/combat.c` (`flames_begin`, `flames_step`, the
wheels' cell and the flames in `sc_transfer` and `sc_draw`); spike `tools/spikes/soma-mode/buer_frames.py`; check
`soma-pictures` (part BU).

- **Aria's wheels and flames, read and measured.** The wheel (`sub_0802FDE4`, read) loads its sheet (vanilla
  0x081E0164, a 4-byte header, then 16 tiles a row) and plays its animation (set 0x08237304); every fourth frame
  (its +0xD) it makes a flame (`sub_08045B44`, a common particle) at its place plus a random amount across and 4 px
  up, its vertical speed -1 px a frame (+0x4C, read) and a further -1/16 passed to the particle (INFERRED an
  acceleration, from the measured rise). Measured (the spike, R in the castle room of arrival
  0x8001; VERIFIED): both wheels show the same cell, the sheet's 8 cells (0x40 apart) 4 frames each in order, cell 0
  on screen frames 1 to 4 from the press; the flames are 8 x 8 entries of Aria's common sheet (vanilla 0x081C2018,
  0x081C2038, 0x081C2058: its cells 0xA1-0xA3) in Aria's OBJ row 7 (colours at 0x08209A60), behind the wheels: from
  frame 4, two every fourth frame, each at its wheel's top-left plus 3 to 5 px across, 6 frames long: cell 0xA3 three
  frames, 0xA2 two, 0xA1 one, rising 0, 1, 2, 3, 4 and 6 px (5 or 6 on the last by the sub-pixel).
- **On the station:** the wheel's cell of the frame copied into its tiles every VBlank (0x86-0x87/0xA6-0xA7, as
  before); flames kept in `struct Flames` (IWRAM 0x03006490-0x030064C3, lane E's round-2 reserve: a colour map, the
  wheels' frame count, four flames) and drawn from OBJ tiles 0x9B (0xA3), 0xBB (0xA2) and 0xBC (0xA1). There is no free
  palette row for Aria's row 7, so each flame colour is put on the nearest colour of Buer's own palette (row 2: its
  reds, oranges and white are within a few steps of the flames', VERIFIED by the distances printed while choosing),
  the map computed when the wheels come out; the random step across is the unit's own (`S_FRAMES` hashed), 0 to 2 px.
  The flames go with the wheels (Aria's would finish their few frames: ASSUMED unnoticeable).
- **The check** (part BU; the blue soul in `struct Guard` set to Buer): for 48 frames the wheels' cell is the sheet's
  ((f - 1) / 4) mod 8; flames none before frame 4, then 2, 4 on the two frames after each fourth; on each fourth frame
  two new 0xA3 flames at their wheels' top-left plus 3 to 5 px across; the flame tiles hold Aria's cells with the
  mapped colours. VERIFIED on the vanilla base (and in the suite on mars-demo). Mutation `noflames`
  (`SC_MUT_BUER_NO_FLAMES`: one still cell, no flames): fails on 47 frames (`build/mut-pictures-noflames`).

Compared by eye: `build/test/soma-pictures/BU-020.png` (a fire wheel and a small flame rising off it). Free in lane
E's tile rows after this: 0x9D-0x9F and 0xBD-0xBF only (Fusion's missile columns).

## 41. Built: the pull-up onto a wall ladder's top (2026-11-17, lane E round 2)

Section 28 put him on a wall ladder's top at once, crouched; Samus takes 23 to 24 frames. `src/soma/soma.c`
(`pull_frame`, the ladder's third kind), `src/soma/soma_gfx.c` (its frames); her measurement is section 28's spike
`tools/spikes/soma-mode/ladder.py` (`HERO=samus`); check `soma-ladder` (extended) and `soma-ladder-mars-demo`.

- **Her pull-up, measured** (the spike's record of her wall climb on the docking hall's poked column, read back from
  `build/soma-mode/ladder/samus.json`; VERIFIED): from her last climbing place (263.5, 95.0): pose 0x19 one still
  frame, then 8 frames up 3 px each (to 71.0); pose 0x1A 4 frames at 68.0 (27 px above the start) moving toward the
  column 2, 1, 1, 1 px; then at 63.75 (the column's top) 1 px a frame on to 247.5; standing (pose 0) the frame after.
  24 frames in all.
- **On the station:** where section 28 put him on the top, he now starts the pull-up (`struct Ladder` kind 3, its
  place and step in `struct Pull`, IWRAM 0x030064C4-0x030064CF, lane E's round-2 reserve) and follows her path frame
  by frame from his own start (x 262), his steps across stopping at his own end (247.75, so 14.25 px across to her
  16); on the 24th frame he is on the top, crouched, and Aria's stand-up follows as before. Nothing else runs on him
  meanwhile (no keys; a hit, a freeze, a hand-over or a room load ends it as any ladder state). Drawn: his two
  hanging frames by turns while he rises (decision 6's borrowed pose), then his crouch's frame (Aria's frame 16, the
  first of animation 2) over the edge: no new art.
- **The check** (`soma_ladder.py` part W): the 24 frames from where the pull-up began are exactly her (dx, dy) with
  his end, the state is 3 for 23 frames and 0 on the 24th, the frames drawn are 131/143 for the first 9 and 16 for
  the next 14; then on the top at (247.75, 63.75) and standing, as before. VERIFIED on the vanilla and mars-demo
  bases. Mutation `nopull` (`SOMA_MUT_NO_PULL`, the old instant placement): fails (`build/mut-ladder-nopull`).
  Pictures `build/test/soma-ladder/L-pull-05.png` and `L-pull-14.png` were looked at: the docking hall's ceiling
  graphics cover him there, because the column and the opened roof exist only in the clipdata the check puts in RAM;
  how the crouch looks over a real ladder's top is not seen (no hand-over arrival lies in a room with rungs).

Not built: her pull-up's refusal under a low ceiling beyond the two cells section 28 already tests; a pull-up onto a
ceiling (Fusion has none).

## 42. Built: the Hippogryph at a ceiling and its refresh in mid-air (2026-11-17, lane E round 2)

The lead's report of 2026-11-13 (section 6): "Soma doesn't bonk his head on ceilings correctly, and it appears he
doesn't get a Hippogryph refresh in midair, when he should, just as he does in Aria." `src/soma/soma.c` (the
Hippogryph's press, the double jump, the vertical code's ceiling, `struct Fault` +0), `src/soma/soma_gfx.c`
(animation 37); spike `tools/spikes/soma-mode/hippo.py` (Aria in the room of arrival 0x8001, whose ceiling a
held jump meets, and the station in the docking hall with a ceiling poked into its clipdata RAM); check
`soma-hippo` and `soma-hippo-mars-demo` (`tools/emu_checks/soma_hippo.py`).

- **Aria at a ceiling, measured** (the spike, every ability soul owned and on; VERIFIED): the Hippogryph rise
  (state 5, animation 36, -9.773 px/f on the press frame) that meets a ceiling puts him in **state 6**: against the
  ceiling, animation 37, vertical speed 0, for the stop's frame and 20 more; the 21st frame after the stop is state 0
  still at speed 0, and the next one falls at 0.227 px/f drawing 36 once, then 12. Over those 21 frames nothing is
  taken: A, L, B and RIGHT pressed or held there do nothing (trials `bonkr`, `bonka`); B and the direction work from
  the next frame. A plain jump at the same ceiling only stops (speed 0.164, no state 6). Where the stop's place lies
  depends on where the rise reached the ceiling's row (his feet at 72.0 to 72.9 px in seven trials).
- **Aria's refresh, read and measured** (VERIFIED): the Hippogryph's flag is bit 4 of the player entity's word +0x10
  (set in cvaos `sub_08019180` with the press, which clears bit 2, the double jump's flag, by its mask 0xFFEFFBFB);
  the double jump (`sub_080190E0`) sets bit 2 and clears bit 4; and in the ordinary air frame (`sub_08018B98`) bit 4
  is cleared once his vertical speed is above 0x12000 (1.125 px/f; 0.5 with the entity's bit 22, read, not measured).
  Measured: the flag still set at 1.117 px/f and cleared at 1.281 in every trial; a second L then starts a second
  Hippogryph (`hdh`, `dhd`); a double jump after the Hippogryph (`hd`) and a Hippogryph after that double jump before
  any fall (`hdl`) both work. So in Aria the Hippogryph comes back in mid-air whenever he falls fast enough, and the
  two moves give each other back.
- **The station before** (the same spike, VERIFIED): the rise stopped at the ceiling and he fell at once with
  animation 36 running on; the Hippogryph came back only on landing, and neither move gave the other back.
- **Built:** the rise meeting a ceiling sets `struct Fault` +0 (IWRAM 0x030064D0, lane E's round-2 reserve) to 21:
  that frame and the next 20 hold him (speed 0, no keys, no gravity; a hit, a freeze ends it), drawn with animation
  37; then the ordinary frame, with 36 drawn once more. The press now also sets Aria's second acceleration to 0
  (Aria's `str r5, [r4, #0x54]`, read; without it his first falling frame after a stop from the ground was 0.164
  instead of Aria's 0.227). The Hippogryph clears his double jump's flag, the double jump clears the Hippogryph's,
  and once the rise is over (his 45 frames) a fall faster than 1.125 px/f clears it. Landing still clears both.
  ASSUMED: the afterimages end at the stop (Aria's were not looked at there); the water variant of the threshold is
  not built.
- **The check** (`soma_hippo.py`, docking hall, a ceiling row 6 poked 32 px over his head): G, UP+L from the ground,
  RIGHT held, A and L pressed while held: speed and place unchanged for the stop's frame and 20 more, animation 37
  throughout, then 0.227 px/f with 36, then 12, and RIGHT taken; R, the flag cleared on the first frame he falls
  faster than 1.125 px/f and a second Hippogryph from L the frame after; D, the double jump after the Hippogryph and
  a Hippogryph after the double jump. VERIFIED on the vanilla and mars-demo bases. Mutation `old`
  (`SOMA_MUT_HIPPO_OLD`, the Hippogryph as before) fails on all three (`build/mut-hippo-old`).

Not measured: steering during the rise (the castle's rooms with Hippogryph room to spare were not found in this
piece; in the 0x8001 room RIGHT held for its three rising frames did not move him in Aria, and the station steers as
in any jump, as `m3-heroes.md` section 5 already says).

## 43. Built: the elevator's floor panel during his ride (2026-11-17, lane E round 2)

The lead's report of 2026-11-12 (section 6): the elevator's floor panel is not drawn while he rides. `src/soma/soma_gfx.c`
(`panel_on`, `sa_hero_transfer`, `sa_hero_draw`), `src/soma/symbols.txt` (`sa_gSamusGraphicsInfo`, end block); spike
`tools/spikes/soma-mode/elevator_panel.py` (`HERO=samus|soma`); check `soma-panel` and `soma-panel-mars-demo`.

- **Fusion, read** (mf `SamusDraw`, `TransferSamusGraphics`, `SamusUsingElevatorGfx`, `sArmCannonOam_UsingElevator`;
  VERIFIED by reading): the panel is not a sprite of the room but Samus's arm-cannon part of her pose
  SPOSE_USING_ELEVATOR (0x17): `gSamusGraphicsInfo.unk_26` bit 0x2000 makes `SamusDraw` put its entries before her
  body, one 32 x 8 or 16 x 8 entry of palette row 3 cycling over four frames (timers 1, 1, 2, 2), tiles 0x40-0x45 and
  0x60-0x65, which `TransferSamusGraphics` fills from `sArmCannonGfx_Elevator_Top`/`_Bottom` (0xC0 bytes each).
- **Measured** (the spike on the soma-elevator image kind, arrival 0x0018, a ride down; VERIFIED): her ride has 275
  frames in that pose and the entry on 269 of them (not the room's first 6); OBJ palette row 3 is Fusion's own (the
  HUD's entries use it too) and fades in with the room. His ride, the same length, had no such entry: his drawing
  replaces hers whole (`sa_hero_draw`, `sa_hero_transfer`).
- **Built:** Fusion's `SamusUpdateGraphics` still runs while he is the hero and fills `gSamusGraphicsInfo` for her pose,
  so while she carries his body in the ride pose his drawing adds her arm-cannon entries before his body, at her
  place by `SamusDraw`'s rule, with the tiles moved by 0x50 to 0x90-0x95 and 0xB0-0xB5 (the thrown souls' rows,
  section 36: a ride clears every soul, `carried_begin`), copied from her graphics pointers every VBlank while the
  pose lasts. Palette row 3 is left as Fusion has it. ASSUMED: nothing of a blue soul's picture is drawn in those
  tiles during a ride (the ghost and the armour use 0x88-0x8F and 0xA8-0xAF; Buer's flames 0x9B, 0xBB, 0xBC).
- **The check** (`soma_panel.py`): Samus and Soma each ride the same elevator in the same image; on every frame of
  the ride his image shows a panel entry exactly when hers does, with her place, shape, size, palette and tile
  (+0x50); the tiles hold her panel's pixels and palette row 3 is the same (compared on the ride's 60th frame).
  VERIFIED on the vanilla and mars-demo bases (275 frames each, 0 different). Mutation `none` (`SOMA_MUT_NO_PANEL`)
  fails on 269 frames and the tiles (`build/mut-panel-none`). Not looked at in a screenshot with the panel on screen
  (the ride's 60th frame has him at the top edge); the comparison is exact.

## 44. Built: his thrown soul passes the sprites Fusion's projectiles pass (2026-11-17, lane E round 2)

Found by round 1's bosses lane (`m8-soma-bosses.md`): the Charge Core-X's closed eye took his spear. `src/soma/combat.c`
(`spear_hits`); check `soma-faults` part S.

- **Fusion, read** (mf `ProjectileCheckHittingSprite` and the power bomb's and contact's loops; VERIFIED by reading):
  a sprite is tested only when `(status & (EXISTS | HIDDEN | IGNORE_PROJECTILES)) == EXISTS` (bits 0, 13, 15) and its
  health is not 0.
- **Built:** `spear_hits` (the Winged Skeleton's spear, the Slime, Mandragora) skips a sprite with HIDDEN or
  IGNORE_PROJECTILES set. **Not changed, for lane W:** the swing's own hit pass (`swing_hit` in `soma.c`, lane W's this
  round) still lacks the same test; the same two-line test belongs there (see the lane notes).
- **The check** (part S: Sector 1 room 21, its Zebesian in slot 1 kept on the spear's centre, its health 999, his HP
  kept): with HIDDEN poked the spear takes nothing, with IGNORE_PROJECTILES nothing, with neither 4 (its health and
  combat.c's count agree). VERIFIED on the vanilla and mars-demo bases. Mutation `skip` (`SOMA_MUT_SPEAR_ALL`) fails
  (4 and 5 taken; `build/mut-faults-skip`). The Charge Core-X fight itself (`soma-boss-charge`) passed in the suite
  with the change.

## 45. Built: UP+B that throws nothing swings his weapon (2026-11-17, lane E round 2)

The lead's rule of 2026-11-12 (`m3-heroes.md` decision 14, "swing as in Aria"): **not built until now** (VERIFIED:
`sc_soul_throw` returned 0 and `soma.c` did nothing more; `m4-soma-combat.md` 10.4 listed it as found and not
repaired). `src/soma/combat.c` (`sc_soul_throw` returns 2), `src/soma/soma.c` (the UP+B branch); spike
`tools/spikes/soma-mode/upb.py`; check `soma-faults` part U.

- **Aria, measured** (the spike in the room of 0x8001; VERIFIED): with no red soul, UP+B is his ordinary swing (state
  1, animation 4 standing, 8 in the air), no MP; with the Winged Skeleton and MP 0 the same; with MP 12 (its cost) and
  13 the spear is thrown (MP 0 and 1 after). **Read** (cvaos `src/code_08033CAC.c`, the throw's tests): no soul, a soul
  of another kind still out, too little MP, as many out as the soul allows, no entity slot: each returns before the
  throw, and the press is then the ordinary attack (INFERRED for the cases not measured).
- **Built:** `sc_soul_throw` returns 2 for no red soul, too little MP or too many out; the UP+B branch then starts the
  swing of his stance (ground or air) and counts it (`struct Fault` +3). A red soul the unit does not have yet still
  does nothing (Aria would throw it; that is the other souls' work, lane O). Crouched UP+B is not changed (nothing).
- **The check** (part U, the save room): no soul and MP 0 give the ground swing (combat.c's attack state kind 1 on the
  press frame, animation 4) with MP unchanged; MP 80 throws (MP 68); the Bat (not built) does nothing. VERIFIED on the
  vanilla and mars-demo bases. Mutation `upb` (`SOMA_MUT_UPB_NONE`) fails on the first two (`build/mut-faults-upb`).
  `soma-combat` part E (no soul: nothing thrown, no MP) still holds; its description now says it swings.
- **Round 3 (2026-11-18):** the Bat is built (lane O, `m8-soma-souls.md` 5), so the checks' example of a soul not
  built is now Ukoback (28). Lane O measured in Aria that with the Merman's drops out a second UP+B (frame 30) neither
  throws nor swings (`m8-soma-souls.md` 6), against this section's INFERRED "as many out as the soul allows ... the
  ordinary attack"; the station still swings there. For lane E to measure for the other souls and settle.

## 46. Built: Aria's damage numbers over what he hits (2026-11-17, lane E round 2)

Section 6's third fault ("No damage numbers on station enemies he hits"; the lead's report of 2026-11-12, "Need a
better representation of damage being dealt by Soma to station enemies"). `src/soma/combat.c` (`sc_deal_damage`,
`struct Nums`, `nums_step`, `nums_transfer`, `nums_draw`), `src/soma/soma.c` (one macro: the hit's call goes through
`sc_deal_damage`), `src/soma/symbols.txt` (`sa_aria_digit_tiles`); spike `tools/spikes/soma-mode/dmgnum.py`; check
`soma-faults` part N.

- **Aria, measured and read** (the spike: Soma's swing at a zombie of 00-03, reached by Aria's room request; VERIFIED):
  the number is an entity with the update routine cvaos `sub_08042DE8`, made by `sub_08042B8C` at the hit's place,
  its digits at +0x18..+0x22 (right-aligned, 0x0C blank). Kind 0 (his hits) rises 0.5 px a frame, is hidden on every
  other frame from its 22nd (22, 24, 26) and is gone after its 27th (read; measured on a "17": 27 frames, y 142.5 to
  129.5). In OAM it is one 8 x 8 entry a digit, 5 px apart, palette row 6, tiles 0x80 + digit; the digit tiles are
  uncompressed in Aria's ROM at vanilla 0x081C1DF8 + 0x20 x d (found by their bytes), each a 5 px glyph (columns 2-6)
  in two colours, 0xC (0x14C9, a dark outline) and 0xF (white).
- **Built:** every hit of his goes through `sc_deal_damage`, which deals it with Fusion's own routine and, when the
  sprite's health fell, makes a number of the health taken. The swing's hit pass is reached without changing it:
  `soma.c` defines `sa_ProjecileDealDamage(slot, damage)` as `sc_deal_damage(...)` after its declaration (the swing is
  lane W's this round); the thrown souls' `spear_hits` calls it directly. At most three numbers at once (the oldest is
  replaced), `struct Nums` at IWRAM 0x030064E0-0x030064FF (lane E's round-2 reserve). A number's digits are put
  together into two tiles (up to three digits of 5 px) every VBlank while it lasts, in lane E's last free tiles
  (0x9D-0x9E, 0xBD-0xBE, 0x9F with 0xBF), coloured with the nearest of Fusion's OBJ palette row 3 (the HUD's: it does
  not flash with him; Aria's outline comes out grey, 0x4242 in the screenshot, its white white), and drawn in front of
  his thrown souls, centred over the middle of the sprite's hitbox, rising and blinking by Aria's figures above.
  **Reading, for the lead:** the figure is the health the hit took on the station (Fusion's units: a few points a
  swing at `SOMA_DMG_OUT_K` 10, 5 for the spear against a Zebesian), not Aria's figure for his attack; the balance
  piece (E7) may change what is shown. ASSUMED: where Aria puts the number against the enemy's picture (its entity's
  place was not related to the zombie's sprite); the station's middle of the hitbox. Fusion rewrites 0x9C-0x9F and
  0xBC-0xBF when it loads Samus's missile graphics (not while he plays; the tiles are written every frame a number
  shows anyway).
- **The check** (part N, Sector 1 room 21, its Zebesian kept on his spear: it takes nothing from a swing, having no
  beam weakness): the hit made one number whose figure is the health taken (5); its two OAM entries show on frames
  1-21, 23, 25, 27 after the hit (Fusion shows OAM a frame late: Aria's 27 frames less its 22nd, 24th and 26th), rise
  10 px over 20 frames, and its tiles are Aria's digits as composed. VERIFIED on the vanilla and mars-demo bases.
  Mutation `nonum` (`SOMA_MUT_NO_NUMBERS`) fails N (`build/mut-faults-nonum`). Looked at
  (`build/test/soma-faults/N-number.png`, pixels read): the "5" is there, partly under the Zebesian's own entries
  (lower OAM numbers than his). Not checked by an emulator run: a swing's number (the same function through the
  macro; the room's Zebesian is not hurt by swings).

## 47. Built: his attack and defence from what he wears (2026-11-17, lane E round 2)

The balance piece's first half (`m8-orchestration.md` 6, E7; section 12's "His figures", section 21's "Not yet").
`src/soma/combat.c` (`sc_bal`, `sc_def`, `weapon_worth`, `red_worth`, `blue_worth`, `attack_box`; `sc_swing_begin`
puts the swing's worth in WeapState +2), `src/soma/life.c` and `soma.c` (damage in with his own DEF), `src/soma/hero.c`
(one marked line: a level gained computes his figures again), `src/soma/symbols.txt` (`soma_a_armour`,
`sa_aria_attack_kinds`); spike `tools/spikes/soma-mode/balance.py`; check `soma-balance` parts A, S, W, D.

- **Aria's rule, read** (cvaos asm `sub_0804AD9C`, `sub_0804ACD4`; C `sub_08021C44`, `sub_08021F64`, `sub_08021F84`):
  for the weapon (player block +0x0C, the weapon table at vanilla 0x08505D3C, 28 bytes a record), the armour (+0x10)
  and the accessory (+0x11; armour and accessories are one table at 0x085063B0, 20 bytes a record), 0xFF none: their
  +0xA and +0xB are summed (the equipment's ATK and DEF, Aria's +0x131FC and +0x131FE) and their signed +0xC..+0xF
  added to STR, CON, INT and LCK; then **ATK = STR + the equipment's ATK** and **DEF = CON / 2 + the equipment's DEF**,
  never under 0 (VERIFIED read). Aria computes them when its menu closes, not at a room change or a hand-over
  (VERIFIED: the spike's poked block changed nothing until the menu was opened and closed).
- **Measured** (the spike, `MODE=stats MENU=1`): a new Soma ATK 15, DEF 11 (STR 10, CON 12, the Knife's ATK 5, Casual
  Clothes' DEF 5); with STR 20, CON 30, INT 40, the Baselard (ATK 19), armour 2 (DEF 11, CON + 2) and accessory 0x1A
  (DEF 3, INT + 1): ATK 39, DEF 30, STR 20, CON 32, INT 41, exactly the rule (VERIFIED).
- **What a hit of his is worth** (`sub_08021530`, read, and measured on 00-03's zombies by their damage numbers): a
  weapon's swing is ATK x Aria's attack-kind table [3] / 16 (the table read from the image; [3] is 16, so ATK itself):
  17 at ATK 15 and 42 at ATK 35 against a zombie (its weakness x 1.25 and DEF 1 in `sub_0806B7D8`, read: 18 x 255 / 256
  and 43 x 255 / 256; VERIFIED). A red soul is (STR x its multiplier / 10 + INT / 4 + 6 x the multiplier) / 16, the
  multiplier at the soul's record +0xA: the Winged Skeleton's spear (45) 22 at INT 11 and 24 at INT 41 (19 and 20 before
  the zombie's weakness; VERIFIED). The blue souls' rule is section 48's.
- **Built:** `sc_bal` reads his base stats and equipped bytes from his record and the two tables from Aria's half of the
  image, at every resolve (arrival, his page's choices) and after a level gained on the station; his ATK, DEF, STR and
  INT are `struct Bal` at IWRAM 0x030064D4 (struct Fault +4..+F, lane E's). The swing's worth goes in WeapState +2 when
  the swing begins (combat.c `sc_swing_begin`, after soma.c's `swing_start` put the weapon's own ATK there; capped at
  255), so lane W's `swing_hit` divides it by the scale unchanged. Damage in: `2 x c x figure - DEF` with his DEF in
  place of `numbers.h` `SOMA_DEF` (life.c and soma.c). Without a valid record a new game's figures stand in.
- **What it changes** (INFERRED from the rule): a new Soma's Knife is now worth 15 (it was the Knife's own 5), 1.5 a
  swing on the common scale (K 10, which `port-soma-hud-menu.md` 3 chose for ATK 15); the first spear is worth 19 (it
  was the soul's multiplier, 45), 1.9 a throw; Mandragora 175 (it hurt nothing before). Armour now matters: DEF 30 takes
  a Hornoad's touch (15) from 19 to 1.
- **The check** (`soma-balance`, the soma-exp image): A, in the castle the block above and Aria's own menu: Aria's
  figures read from its RAM (39, 30, 20, 41); S, that block as his record, a hand-over to Sector 1's tube room: the
  unit's figures are Aria's; W, one swing at a Hornoad: 3 (39 / 10) and WeapState +2 is 39; D, the Hornoad's touch:
  2 x 15 - 30, so 1. VERIFIED on the vanilla and mars-demo bases. Mutation `const` (`SOMA_MUT_BAL_CONST`: ATK the
  weapon's own, DEF 11) fails S, W, D (and M) (`build/mut-balance-const`).
- **Not as Aria** (ASSUMED or not built): the yellow soul's changes to his figures (`sub_08031FC4`, after the menu) and
  the curse's quartering; Aria's x 0.8 under its flag +0xA1 bit 4 (ASSUMED the hard mode); the armour's resistances
  (+0x10; Fusion's hits have no element); armour 0x17's one-in-four miss in `sub_08021654`; the swing's worth above
  255 (a WeapState byte).

## 48. Built: what his souls do to station enemies (2026-11-17, lane E round 2)

The lead's gate souls as weapons. `src/soma/combat.c` (`blue_touch`, `attack_box`, Buer's wheels in `guard_step`, the
dash in `sc_panther_blocks`, Mandragora's scream in `mandragora_step`); the same spike (`MODE=hit`); check
`soma-balance` parts B, P, M.

| Soul | Aria (00-03's zombies, their damage numbers; VERIFIED unless said) | On the station |
|---|---|---|
| Buer (blue) | its wheels hurt what they touch: 16 at INT 11, 31 at INT 41 (Aria's +0x131C2 is 12 while it is out: 12 + 1 x INT / 2, no weakness); the same zombie every 25 frames (twice) | a wheel's box (10 px either side of its middle) hurts a sprite with Fusion's bomb weakness (beam and bombs) by that worth / K; then not that sprite for 25 frames |
| Black Panther (blue, held) | his dash hurts: 15 at INT 11 (+0x131C2 8: 8 + 5, x 1.25 the zombie's weakness) | his dashing body hurts a sprite with the speed booster / Screw Attack weakness by that worth / K, 25 frames apart a sprite |
| Mandragora (red) | its scream hurts each zombie near it once, 174 (the red-soul rule with its multiplier 400: 175), on the throw's first frames | every sprite in its box (64 px either side) with the power bomb weakness, once a throw, through the scream's 28 frames |
| Giant Ghost (blue) | no damage in three runs (about 1,500 frames with zombies walking into it; +0x131C2 30 while out); he was hurt through it | nothing (its body still breaks Screw Attack blocks, section 26) |
| Giant Bat (blue) | no damage while flying into zombies; he was hurt | nothing |
| Winged Skeleton, Slime (red) | section 47's red-soul rule | that rule in place of the multiplier |

- **Reading, for the lead:** the station's weakness for each soul follows the gate it opens (bombs, speed booster,
  power bomb), as the spear counts as a missile. The 25-frame wait is the measured interval of Buer's hits on one
  zombie; whether it is the zombie's recovery or the wheel's own was not established (ASSUMED the same for the dash).
- **The check** (`soma-balance`): B, Buer (Guard +1 poked to 4), R, a Hornoad kept beside him at a wheel's height:
  five hits of 3 or 4 (32 with INT 41, / 10, remainders carried) in 200 frames, 25 or 39 frames apart; P, Black
  Panther, RIGHT+R into a Hornoad: one hit of 2 (28 / 10); M, Mandragora (his red soul poked to 38), UP+B: the Hornoad
  in front lost 20 (200 / 10), once. VERIFIED on both bases. Mutation `harmless` (`SOMA_MUT_SOULS_HARMLESS`) fails B,
  P and M (`build/mut-balance-harmless`).
- **RAM:** 0x030063DC-0x030063F3, a byte per sprite slot (the blue souls' wait); soma-panther's canary keeps
  0x030063F4-0x030063FF.

## 49. Built: the boss scale in `numbers.h`, and what bosses do to him (2026-11-17, lane E round 2)

- **His damage against bosses.** `BOSS_DMG_OUT_K` moves from `boss.c` to `numbers.h`. Lane B's reason for 4 (his first
  red soul about Samus's missile, 10) took the soul's multiplier (45) as its worth; with Aria's rule (47) a new Soma's
  spear is worth 19, so **K 2** keeps the reason (9.5 a spear). The Knife is then 7.5 a swing against a boss (it was
  1.25), which answers lane B's "about 120 swings" against Arachnus with about 20 (INFERRED). PROVISIONAL, for the lead.
  `soma-boss-charge` now sets the eye's health to what three spears take (28 at K 2; the bot reaches the eye about three
  times before it settles where the spear cannot reach it, measured) and his HP to 9999, and wants three spears of the
  rule on the boss scale (VERIFIED: 28 dealt, 3 boss hits). Its mutation `k` (bosses on K 10) still fails it.
- **What bosses do to him, against Samus in the same fights** (`tools/spikes/soma-bosses/drive.py`, the MARS mode
  image, each standing still once the boss is out; VERIFIED): the Charge Core-X's touch and shot cost her 15 and 30 of
  99 energy and him 19 and 49 of 320 HP (2 x figure - 11); she lasted about 370 frames, he about 750. Zazabi did not
  touch her before its grab (pose 0x3C), which emptied her 99 in about 830 frames, about 1,550 after she landed; his
  grab is dropped (lane B) and its touches cost him 59, dead about 1,165 frames after landing. **Rule, provisional:**
  a boss's or its Core-X's hit is its Fusion figure x `numbers.h` `BOSS_DMG_IN_NUM / BOSS_DMG_IN_DEN` before his own rule
  (life.c, by `boss.c` `boss_sprite`), now **1 / 1**: over the two fights he already lasts about as long as she does
  (twice as long against the Charge Core-X, three quarters against Zazabi), so no factor is proposed before the lead
  plays them. Not checked by a mutation (1 / 1 changes nothing).
- **Round 3 (2026-11-18):** the red souls' figures above (and "K 2 keeps the reason") are superseded by
  `m8-soma-engine-r3.md` 4: a new Soma's spear takes what Samus's normal missile takes (10) from any sprite weak to
  it, bosses included, every other red soul Aria's own proportion to it; `BOSS_DMG_OUT_K` now scales only his swings
  and blue souls against bosses.

## 50. Aria's LEVEL UP sign, measured (2026-11-17, lane E round 2); built in round 3 (`m8-soma-engine-r3.md` 8)

Section 20's "Not done". Measured with `tools/spikes/soma-mode/balance.py` `MODE=levelup` (a new Soma's experience
set to 83, one short of level 2, his swings at 00-03's zombies; `build/soma-combat/balance-levelup/`), and read:

- After the level is gained Aria calls `sub_080455BC(0)` (cvaos asm, read): an entity drawn by `sub_08045454` from
  Aria's common sheet (vanilla 0x081C15F4) in OBJ palette row 6, with an OAM affine matrix, and Aria's song 0xBC played
  once. Its +0x19 is its life, 60 frames (VERIFIED: the entity existed 61 frames, its counter +0x0D 1 to 61). It
  stands about 32 px over his feet, at his x (120, 111 on screen with him at 120.5, 143; VERIFIED), the word LEVEL UP
  about 40 x 8 px with sparkles (`sub_08045270`, on every odd frame up to the 39th) around it (looked at:
  `lv-04.png`, `lv-30.png`). Its scale grows over its first 8 frames and shrinks from its 8th to its 15th by Aria's sine
  (read; not measured frame by frame).
- **The game stops while it shows:** on the sign's 2nd frame `sub_0800C5A8(0)` and EwramData +0xA074 bit 0 (read: the
  menu is refused and the entities other than the sign stand still) until its last, when both are put back (read; the
  zombie beside him did not move in the pictures, INFERRED).
- **Why not built in this piece:** it needs about eight OBJ tiles for the word and two or three for the sparkles, and
  lane E's tile rows have none left (section 46); a row must first be measured free while he plays, and the station's
  60-frame stop (Fusion's own time-stop, as MARS's item jingle uses) designed. Left for the next agent of the lane,
  with these figures.
- **Round 3 (2026-11-18): built** (`m8-soma-engine-r3.md` 8): the word, its sparkles and the stop, frame by frame as
  Aria's, in the highest sprite graphics slot the room leaves free.

## 51. Integration of round 2: pickups, weapons and souls merged (2026-11-17)

Lane E worked in the main checkout (sections 35-50). Lanes P, W and O worked in worktrees; they were merged into
`m1/crossing-prototype` with `git merge --no-ff`, each after its notes said the suite was green at its last commit
and its worktree was clean (VERIFIED: `git status` in each), and after its diff was read: `soma/r2-pickups` at 2c76237
(merge ba1bd1f), `soma/r2-weapons` at 89f9e32 (84b51e6), `soma/r2-souls` at 7db82ba (f7dfecd). Their write-ups are
`m8-soma-pickups.md` 12-13 (the Quarantine Bay's tank, round 1's gaps, the first slice walked with keys),
`m8-soma-weapons.md` (the castle's weapons drawn, then swung by class) and `m8-soma-souls.md` (every other soul
surveyed by kind; the stat yellow souls).

- **Conflicts and how they were resolved** (VERIFIED, each file read after the merge):
  - `src/soma/symbols.txt`: the blocks appended at the end by lanes E, P, W and O, all kept.
  - `combat.c` `sc_swing_begin`: lane E's E7 writes the swing's worth (Aria's ATK, `weapon_worth`) into WeapState +2
    after `soma.c` `swing_start`; lane W replaced the three-class animation table with `weapons.c` `sw_anim` and
    `sw_end_anim`. Both kept: the worth is written, then lane W's animation and recovery are chosen.
  - `soma_gfx.c` `sa_hero_draw`: lane E's Giant Ghost (in front of him) and elevator panel, then lane W's weapon
    (`sw_draw`), then his body. The order of the ghost against the weapon in OAM was not measured in Aria (ASSUMED:
    the two seldom show together, the ghost being a red soul thrown with UP+B).
  - `soma.c` `swing_start` and `life.c` `soma_damage_in`: lane O hooked the weapon's own ATK and the constant DEF, which
    lane E's E7 had replaced by Aria's own figures. Lane O's hooks were moved onto E7's figures instead: `combat.c`
    `weapon_worth` gives `souls_swing_atk(ATK)` x the weapon kind's 16ths, and `sc_def` gives `souls_def(DEF)`, which
    `life.c` and `soma.c` take damage through. No double count: E7 reads his stats from the record without the
    yellow soul (its section 47 says so), and the check below gives Aria's own figures exactly (VERIFIED).
  - `tools/emu_checks/soma_souls.py`: its yardstick changed with E7 (DEF was 11 + the soul's part, ATK the weapon's +
    the soul's part); it now wants Aria's own DEF after the soul and Aria's own ATK after the soul with the record's
    Broadsword in place of the weapon Aria wore. Result: none ATK 30, DEF 11; Triton ATK 46; Dead Crusader DEF 19;
    Red Crow as none (VERIFIED, `soma-souls-stats`). Its mutation `none` still fails it (VERIFIED, recorded in
    `build/mut-souls-none-r2i`).
  - Lane W's `swing_hit` already skips hidden and projectile-proof sprites (lane E's E6 note asked for it) and still
    calls `sa_ProjecileDealDamage`, which lane E's macro routes to the damage numbers (VERIFIED by reading).
- **Nothing claimed twice** (VERIFIED): the 77 patch sites of `src/*/patches.json` do not overlap by engine, address,
  length and base (a script; `fusion-mars-tank-index` ends where `soma-pk-tank` begins); `make guards` all ok. RAM:
  lane E up to 0x030064FF in its reserve, lane P inside 0x03006400-0x0300647F, lane W 0x03006540-0x0300659B, lane O
  none; lane W's EWRAM 0x02018000-0x02019BFF is named by no other file in `src/` (grep). OBJ tiles: lane W
  0x10-0x1F/0x30-0x3F, lane E 0x80-0xBF's soul rows; palette rows: lane W 1, lane E 2 and 3 (read only). The rows are
  in `m3-heroes.md` 6.
- `make test JOBS=10`: 187 unit tests OK, 214 emulator checks PASS, none failed or skipped, on the first run after the
  three merges (VERIFIED). `make samus-mode`: SHA-1 e48b267d87569d5bfa9410e2f7f1680ff9632ac1, the same as the suite's
  `samus-mode` check image (VERIFIED). `make demo`: 8c23d7a3e2cabb4de157f349f4dbaa88aa3a65fc.
- Not done: nobody played the merged image; the walk's legs past the first slice (`m8-soma-pickups.md` 13.3) were not
  re-run with lane E's new balance and lane W's swing (only `soma-walk`, which passes); no new mutation runs other
  than the souls check's.

## 52. Built: the ledge grab, and the way into Arachnus's arena from above (2026-11-18)

The lead (`00-lead-directives.md`, 2026-11-18): "Samus can grab ledges to traverse higher, and Soma can't. Can you add
a ledge grab function for Soma so he can get through the room prior to Arachnus (from above)". `src/soma/soma.c`
(`ledge_grab`, `ledge_frame`, `ledge_pull`), check `soma-ledge`.

- **Fusion's rule, read** (mf `samus.c`; Fusion sub-pixels, 4 a pixel, 64 a block). The grab, in
  `SamusCheckCollisions`: in the air, not rising, the direction she faces held, nothing solid 32 under her feet or 160
  over them, solid in front of her hand (31 ahead of her middle) 112 over her feet and free 128 over them. Her feet are
  then put 139 under the ledge's top (`SamusSetPose`: the block's start + 11, or the next block's). Hanging
  (`SamusHangingOnLedge`, probes 32 ahead): UP pulls up where the cell over the ledge and the one over her are free,
  unless the cell above that is solid and she has no Morph Ball (then she stays), and lets go where they are not; A
  with DOWN lets go; A with the other direction is her wall jump; A with her own direction pulls up where UP would; A
  otherwise is a hop of 4 px a frame (`SUB_PIXEL_TO_VELOCITY(QUARTER_BLOCK_SIZE)`); DOWN lets go.
- **On the station, for him:** the same tests from his feet and middle, his body Aria's (28 px tall, so the ledge's
  top is at his raised hands). The Morph Ball's part is his slide (Skeleton Blaze): with it he may pull up into one
  block of room, crouched. The wall jump is his jump, as from a wall ladder (`m8-soma-mode.md` 28); holding on gives
  the double jump back, as on a ladder. The pull-up is lane E's path for the ladder's top (Samus's own 24 frames,
  section 41), ending crouched, Aria's stand-up following. His pose is the ladder's borrowed hanging frame (decision 6).
  The grab is tried after the ladders' at the end of a frame in the air, as Samus's order has them; no grab while he
  is the bat, slides, is knocked back or frozen.
- **One difference, made on purpose.** Samus never falls faster than 4 px a frame (`SAMUS_Y_VELOCITY_CAP`), which is
  exactly the window her test looks through (128 - 112 sub-pixels), so no ledge she passes goes untested. He falls up
  to 6 px a frame (`FALL_MAX`), so the test is made at her steps over the stretch his feet crossed in the frame. The
  same rule and the same guarantee; nothing changes below her speed (INFERRED from the code; the check's catches are
  all at or near a jump's top).
- **The way into the arena from above, walked with real keys** (Main Deck 0/38, the room's map is
  `m8-soma-pickups.md` 13.3 1's). From door 88 a shaft (blocks 34-38) rises 12 rows to the top corridor; its only holds
  are two one-block notches, (39, 13) and (35, 10), and the corridor's edge (39, 8). Right of the corridor an overhang
  leaves a two-block gap over a pit. The climb: A with RIGHT at the shaft's right wall, he catches (39, 14)'s top on
  the way down; A with LEFT (the jump away) and the double jump, (35, 11)'s top; A with RIGHT, (39, 8)'s top; UP onto
  the corridor; off its end into the pit (the overhang's wall keeps him off its right side until the floor); at the
  pit's right wall A with RIGHT and the double jump, (49, 11)'s top; UP into the gap, where he stands (Samus, taller,
  could not); then along the gap and down the room's right shaft into the arena. Without the grab the shaft's floor
  is as high as he gets (lane P's walk, leg r10).
- **The check** (`tools/emu_checks/soma_ledge.py`, the playtest image, the double jump poked as the walk gives it by
  keys in the Quarantine Bay, the room loaded through door 88): each of the four catches has his feet exactly 139
  sub-pixels under the ledge's top (1035, 843, 651, 843); he stays 10 frames with no key; A with the other direction
  takes him off; the two pull-ups end with his feet on the ledge's top (511, 703), standing in the gap; the walker
  takes him to block (52, 30) of the arena; no grab on the journey, 3 grabs and 1 pull-up in the shaft. VERIFIED,
  about 40 s. Mutation `none` (`SOMA_MUT_NO_LEDGE`): no catch, he stays on the shaft's floor; fails
  (`build/mut-ledge-none`).
- **RAM:** none new: the hang is the ladder struct's kind 4 (`struct Ladder`), the pull-up its kind 3 with `struct
  Pull`. Found on the way: `soma.c` calls `struct Fault`'s bytes +4 to +F free, but they are `combat.c`'s `struct
  Bal` (his ATK at 0x030064D4: it read 15 when Fusion started with him; `m3-heroes.md` 6 has it right). A first
  version of this piece counted grabs there and would have written over his ATK; it now counts in `struct Ladder` and
  `struct Pull`, and the comment in `soma.c` says whose the bytes are.

Not done: the walker (`soma_walker.py`) does not plan with ledges yet (round 3: it does now, `m8-soma-pickups.md` 17), so the check scripts the climb's keys and hands
over to the walker only below it; Samus's own grab in the same shaft was not run for comparison (her figures are read,
not measured); Fusion's hop (A alone) and the pull-up into one block with the slide are built but not run by the
check; Arachnus's fight is lane B's (`m8-soma-bosses.md`).

## 53. Integration of round 3: the lead's playtest notes of 2026-11-18 (2026-11-18)

Round 3 (`m8-orchestration.md` 10) put every lane in a worktree, the engine's too, because another session (Samus in
the castle) wrote in the main checkout. The integration therefore merged in its own worktree: branch `soma/r3-i`, cut
from `m1/crossing-prototype` at 66d2dc0, the five branches merged into it with `git merge --no-ff`, the trunk then
brought to it by a fast-forward, which keeps the other session's staged and unstaged files as they are (`git merge`
refuses any non-fast-forward merge while the index holds staged changes: VERIFIED in a scratch repository, as is the
fast-forward that keeps them). Merged, each after its diff was read, its worktree found clean and its notes saying the
suite was green at its last commit (VERIFIED: `git status` in each worktree; lane E's last commit, 1b29aee, is a
document and a spike after the green 6d4c261), and none of its files among the other session's uncommitted ones
(VERIFIED, the two lists compared):

| Branch, at | Merge | Lane's write-up |
|---|---|---|
| `soma/r3-e` 1b29aee | 54fb176 | `m8-soma-engine-r3.md` (new): E8-E13 |
| `soma/r3-p` 937598c | 1684dc7 | `m8-soma-pickups.md` 14-17 |
| `soma/r3-x` e832793 | 5d4cd38 | `m8-soma-x.md` (new) |
| `soma/r3-b` a7e689d | c7262cc | `m8-soma-bosses.md` 8 |
| `soma/r3-o` e236094 | 90268e5 | `m8-soma-souls.md` 5-6 |

Then d7b2271, the integration's own repairs where the lanes met (53.2).

### 53.1 The lead's ten notes, one by one

| # | The note (2026-11-18) | State | What and where |
|---|---|---|---|
| 1 | Backdash doesn't cancel a weapon animation | **Built, checked** | Aria measured first (288 ground trials over the nine swing classes; the attack state's L test read): L ends a ground swing from the frame after the press to the attack state's last and starts a back-dash at 3.75 px; not crouched, in the air, in a throw or with UP; B during a back-dash swings at once. `m8-soma-engine-r3.md` 1, `soma-bdcancel` (`-mars-demo`), three mutations |
| 2 | Soul drops as Aria's breakable canisters, the soul flying out and into Soma | **Built, checked** (lane P, P7) | A canister taken as Soma breaks as Aria's (song, puffs), each soul flies into him on Aria's homing rule with its sparkles and burst, MARS's box after. `m8-soma-pickups.md` 16, `soma-canister-break`. Two of 25 canisters run; Aria's new-soul pause not drawn |
| 3 | Slime persists after a door | **Built, checked** | Aria measured at a door: the Slime and Mandragora end, kept souls move with him, nothing is drawn through the change. `m8-soma-engine-r3.md` 2, `soma-souldoor` (`-mars-demo`) |
| 4 | Slime hits only once; should hit again on a ricochet | **Built, checked** | Aria's red-soul wait per enemy read (15 + 1 frames) and measured (a held Slime hits every 16 frames); the station the same, a real ricochet hitting on both passes. `m8-soma-engine-r3.md` 3, `soma-slimehits` (`-mars-demo`) |
| 5 | Red souls too weak; the Winged Skeleton = one regular missile, the rest scaled from it | **Built, checked; a figure for the lead** | Fusion's missile read and measured (10); a new Soma's spear now takes 10 from any sprite weak to missiles, bosses included, the Slime 31 a hit and Mandragora 88 by Aria's own figures, lane O's Bat 13.3, bone 16.6 and Merman 14.4 by the same rule (INFERRED, lane E's arithmetic; not measured on the merged image); they grow with his STR and INT. `m8-soma-engine-r3.md` 4 (its Readings in 4.8), `soma-redsouls` (`-mars-demo`) |
| 6 | Grave Keeper in the first bundle though he starts with the back-dash | **Built after the integration** (section 54) | Lane P first moved it to the last canister (`m8-soma-pickups.md` 14). The lead's later answer (`00-lead-directives.md`: he owns it from the start, it is no pickup) is built in `m8-soma-pickups.md` 18: a new Soma's record holds it owned and switched on from New (Aria's own back-dash in the castle works from the start, `soma-mode` step `grave`), and no canister holds it |
| 7 | Item sprites for the pickups | **Built, checked** (lane P, P6) | While Soma is the hero each station tank spot shows Aria's own item icon, or a soul canister's upper half in its first soul's colours. `m8-soma-pickups.md` 15, `soma-pickup-pictures` |
| 8 | Enemies don't drop green X | **Built, checked** (lane X, X1) | Fusion's own choice runs on his HP and MP read as her energy and missiles: green X come as they come for Samus. `m8-soma-x.md` 1, `soma-x-kind` (`-mars`) |
| 9 | The Gadora's red X was grey | **Built, checked** (lane X, X2) | His soul borrowed OBJ row 2 and nothing gave Fusion's colours back; now given back the first frame no soul borrows it. While a soul is out a red X still shows the soul's colours (for the lead). `m8-soma-x.md` 2, `soma-x-red` |
| 10 | No "holding up" pose | **Built, checked** | Aria measured and read: UP held standing still counts four frames, then animation 23 plays once. `m8-soma-engine-r3.md` 5, `soma-uppose` (`-mars-demo`) |

Also built in round 3, from section 9's list: a weapon's ATK read as a byte, proven with Burtgang (`m8-soma-engine-r3.md`
6); the Giant Ghost's and Mandragora's sounds (7); Aria's LEVEL UP sign (8); the walk's blockers re-measured (9;
section 6 above); Serris, Mega-X and the Wide Core-X fought as Soma (`m8-soma-bosses.md` 8); the first canister's red
souls, the Bat, the bone and the Merman (`m8-soma-souls.md` 5-6); the walker's ledges and the walk on past Arachnus
(`m8-soma-pickups.md` 17).

### 53.2 Where the lanes met

- **Conflicts** (VERIFIED, each file read after the merge): the blocks appended at the end of `src/soma/symbols.txt`
  (lanes E, P, X, O) and `src/soma/patches.json` (P's `soma-pk-anim`, X's `soma-x-kind`), all kept; `soma_boss.py`'s
  mutation table (E's `red`, B's `r3` and `heavy`), every key kept; `combat.c` `sc_soul_throw`, where lane E's
  Mandragora sound and lane O's red souls' branch met, both kept. No symbol name is defined twice but for the
  per-base pairs that were there before.
- **Lane O's red souls on E10's scale.** Lane O's `sc_red_hits` (the spear's rule for a box) called `attack_box` with
  the arguments of before E9 and E10. It now passes `WEAK_MISSILE | ON_MISSILE` and no wait array, as `spear_hits`
  does, so the Bat, the bone and the Merman's drops take their missile-scaled figure from a boss's sprite as from any
  other (lane E's note asked for it; without `ON_MISSILE` a boss would take five times that). E9's door rule moves
  lane O's souls with him at a door (they are not the Slime or Mandragora); what Aria does with them at a door was
  not measured (ASSUMED as the spear).
- **Frame time.** With every lane's per-frame work in one image, `soma-weapon-gfx-mars-demo`'s crouched Claimh Solais
  swing drew 21 frames against Aria's 20 (VERIFIED, the merged suite): the swing is within a few cycles of Fusion's
  frame, as lanes E and X had warned. `combat.c` gives the time back without changing what anything does:
  `sc_souls_step` tests the blue souls' 24 waits four a word (six tests on a frame with none running) and `sc_draw`
  skips an empty spear slot at once. The check passes again (VERIFIED). Any more per-frame work may tip it again.
- **The boss checks after E10.** Since E10 a red soul takes Samus's missile's 10 from any sprite, so lane B's mutations
  `r3` (Serris off `boss.c`'s list) and `k` (the Wide Core-X on the common scale) gave steps of 10 and passed the
  steps' tests (VERIFIED: 10, 10, 10 under each). `soma-boss-serris` and `soma-boss-wide` now also want `boss.c`'s count
  of boss hits to cover every step, as `soma-boss-charge` does since E10; both mutations fail by it (VERIFIED,
  `build/mut-boss-r3-r3i`, `build/mut-boss-k-r3i` in the integration's worktree). Lane B's `heavy` names a define no
  source tests: it changes nothing (left for lane B).
- **`soma-x-red` after E10 and P8.** With E10's spear and lane P's P8 walker (alternating throws) the spears also
  killed another sprite of room 0/10, whose yellow X (row 4) failed "one X, every X entry in row 2". The check now
  judges the X in the Gadora's own sprite slot and the OAM entries drawn about it; the other X is recorded. Its
  mutation `kept` still fails (VERIFIED, `build/mut-x-kept-r3i`).
- **Sprite slot 7.** The LEVEL UP sign and a broken canister both take sprite slot 7's tiles and row 15, at different
  times (INFERRED: each stops the world; not checked). The sign's free-slot test reads the room's sprite set; P7's
  checks the slot's index only, and 17 of Fusion's 130 sets reach slot 7 (lane E's count): for lane P.

### 53.3 Nothing claimed twice

The 79 patch sites of `src/*/patches.json` do not overlap by engine, base, address and guard length (VERIFIED, a
script); `make guards`: 321 ok. RAM, read from the structs and a grep of `src/` (VERIFIED): lane E 0x030067C0-0x030067E3
and 0x0300648A-0x0300648E; lane P 0x03006660-0x0300666C and EWRAM 0x0201A000-0x0201AFFF; lane X 0x03006800-0x03006827;
lanes B and O none. Each range is named only by its lane's files. OBJ tiles and rows: lane O's red souls inside the
spear's and Mandragora's tiles (one red soul equipped at a time), row 2; the sign and the canister share slot 7 at
different times (53.2). The rows are in `m3-heroes.md` 6.

### 53.4 The suite and the image

- Before any merge, the trunk at 66d2dc0 in the integration's worktree: `make test JOBS=10`, 187 unit tests OK and 220
  emulator checks PASS, none failed or skipped (VERIFIED).
- After the five merges: 192 unit tests OK (lane P's five new ones), 241 of 243 emulator checks PASS; the two that
  failed, `soma-weapon-gfx-mars-demo` and `soma-x-red`, are 53.2's frame time and Gadora's X (VERIFIED). After d7b2271:
  192 unit tests OK, 243 emulator checks PASS, none failed or skipped (VERIFIED, `make test JOBS=10`).
- `make samus-mode` at d7b2271: SHA-1 538d9e0332714cdbd2143574238ebe9a493fa2b0, the same as the suite's `samus-mode`
  check image (VERIFIED). `make demo`: e23cfb20284c49b596ec9caf2c22aa8867fa00cc.
- The other session's two commits of the same evening (916dfbc, ce1d812: her area doors, the waterfall one way, the
  slope ride undone) were merged into `soma/r3-i` before the trunk took it, and the suite run again on the result:
  192 unit tests OK, 243 emulator checks PASS, none failed or skipped (VERIFIED, `make test JOBS=10` at bf11637).
  There `make samus-mode` gives SHA-1 664c48a5f6a98412b5855c945a4dcc9b9f55964e, the suite's `samus-mode` check image
  (VERIFIED), and `make demo` b0b4d094e864b3d9b576bf2db4b698d8d7e74a71.

### 53.5 For the lead

- **Grave Keeper from the start** (note 6): built after the integration (section 54, `m8-soma-pickups.md` 18).
- **Red souls' strength** (note 5): a figure to try in play. Its Readings (`m8-soma-engine-r3.md` 4.8): anchored at a
  new Soma, so his levels still raise it; against a boss the red figure is the same missile's 10.
- **Mega-X** is hurt only by a charged beam, so only a heavy weapon's swing hurts it; the Charge Core-X gives a sword
  (`m8-soma-bosses.md` 8.3: the generator to require a heavy weapon before Mega-X, any swing to count as charged
  against charge-only sprites, or a heavy weapon at the Charge Core-X).
- **The lidded pockets** (section 16) are now on the first slice's way past Arachnus and Zazabi (lane P's walk).
- **A red X while a soul is out** shows that soul's colours (row 2 is lent; `m8-soma-x.md` 2): every OBJ row is in use
  while he plays.
- Still waiting from before: Skeleton Blaze's placement against Arachnus's arena, Sector 2 room 31, the swing's reach
  on blocks and hatches, the damage number's figure and the boss scale (section 51; `soma-integration` notes).

### 53.6 Not done

- Nobody has played the merged image. Lane P's walk was not re-run on it past `soma-walk`, `soma-walk-ledge` and the
  checks (which pass).
- Not measured in Aria and so not built: what a door does to lane O's red souls (they move with him, 53.2); the
  spear's and Mandragora's own re-hit waits (once a throw); the Slime's end 64 px off the screen
  (`m8-soma-engine-r3.md` 2.6); whether a second UP+B swings while a soul's drops are out (section 45).
- No new mutation runs beyond 53.2's three; the lanes recorded theirs.

## 54. After round 3: Grave Keeper his from New; the trunk verified (2026-11-18, night)

- **Note 6 built** (`m8-soma-pickups.md` 18): the lead's answer "Grave keeper won't be a pickup, soma will start with
  it by default". A new Soma of the mode owns Grave Keeper once and has it switched on from New. The seed's new `start`
  list is written on his record by the Aria unit after Aria's new game, and only when Soma is the hero. No canister
  holds it: Sector 5 room 50's is four souls again. In the castle, Aria's own back-dash now works from the start: L
  moves him 43 px, where without the soul it moves him 0 px (VERIFIED, `soma-mode` step `grave` and its mutation
  `nogk`). On the station nothing changes, since the back-dash was already the mode's grant.
- **The merged trunk**: the first `make test JOBS=10` at 62db874 overlapped the start of this change's edits, and its
  13 failures were all the same build refusal from the half-edited seed (230 PASS); it is not counted. The suite with
  the change: 196 unit tests OK, 243 emulator checks PASS, none failed or skipped (VERIFIED, `make test JOBS=10`).
- **The images**: `make samus-mode` SHA-1 066115523216a1cc7b9ee18bcd07e16d9589e8f6, byte for byte the suite's
  `samus-mode` check image (VERIFIED, compared). `make demo` b0b4d094e864b3d9b576bf2db4b698d8d7e74a71, unchanged
  from 53.4 (VERIFIED): the demos have no `--soma-pickups`.
- **Also**: `m8-soma-souls.md`'s Burtgang ATK 306 is corrected (50: `m8-soma-engine-r3.md` 6). Round 3's six
  worktrees were removed after the check that each was clean and merged (about 16 GB, nearly all test output; the
  branches are kept). Round 4's plan, not started: `m8-orchestration.md` 12.
- **Not done**: nobody has played this image. The other notes stand as 53.1 records them.

## 55. The lead's second playtest notes (2026-11-18, evening): the first batch

The notes and the two choices are in `00-lead-directives.md` (2026-11-18, "the second playtest"). Built in one
session, no lanes (the lead: "Streamline your workflow"). Check `soma-fixes-1118` (the playtest image, Main Deck room
8, one session, about 20 s) and spike `tools/spikes/soma-mode/notes_1118.py`.

| Note | State | What was done, and how it is known |
|---|---|---|
| Red souls break missile blocks | built | Five of the six red souls that work on the station already broke them (the spear's point, the Slime, the Bat, the Skeleton's bone, the Merman's drops; `soma-slime`, `soma-souls-red`). Mandragora's scream now breaks missile blocks in its box as well as Power Bomb and bomb blocks (`combat.c` `mandragora_step`; `soma-mandragora` now puts a missile block in its box: broken, VERIFIED). The other red souls throw nothing yet (not built, 5) |
| The scarf named "Armor" | built | The box says "Accessory" for Aria's armour list from 0x19 on (`pickups.c` `message`; `soma_pickups.kind_word`, unit test `TestKindWord`) |
| Yellow X gives 30 HP | built | An X's energy is now 1 HP a unit (`numbers.h` `SOMA_X_HP_NUM`): a yellow X gives 10 HP. Its missiles stay 4 MP each; the recharge pads keep 3 HP a unit (`soma-life` R/Y, VERIFIED) |
| Recharge text | built | While a recharge pad's box (banner 15, 16 or 17) is up, its text is "HP and MP refilled" (`pickups.c` `soma_pk_render`; images with the mode's pickups only). `soma-fixes-1118` recharge: banner 16, the text, HP and MP filled from 100/20 to his maxima (VERIFIED; mutation `recharge` FAIL) |
| Crouched swings miss floor-level blocks | built | The cause: Fusion's `ClipdataProcess` clears the action after each call, and the swing set it once for its three test points down the box's leading edge, so since stage 4 only the top point ever broke a block (measured: a shot block one block ahead at floor level stayed after a crouched swing; spike). A crouched swing now sets it for each point (`soma.c` `swing_clip`). **Standing and in the air only the top point still acts**: with all three there, the suite showed swings revealing room 45's hidden tank, Mega-X's fight running past `soma-boss-megax`'s 9,000 frames and `soma-swing`'s air case changing (VERIFIED, the suite and an A/B run); that is more than the note asked, so it is a choice for the lead. The two extra calls also cost a frame on the MARS demo base (`soma-weapon-gfx-mars-demo`: the weapon one frame late; the drawing runs close to the frame, `m8-soma-weapons.md` 5.2), so calls that cannot act are no longer made (the lower points standing; an air cell): fewer calls than before the change. `soma-fixes-1118` swing: two floor-level blocks broken by one crouched swing, a head-height block by a standing one (VERIFIED; mutation `caa` FAIL) |
| Buer has no sound | built | Aria's `SkillBuerUse` (cvaos 0x0802FF40, read) plays songs 0x1A5 and 0x92 as its wheels are set up; the station plays both when R brings the wheels (`sound.c` `SOMA_SND_BUER`), on the press frame (Aria's frame not measured). VERIFIED by `soma-fixes-1118` (mutation `sound` FAIL) |
| The Sector 2 softlock (bomb jumps) | built: the Buer hop | Below |
| Canister graphic | not yet | |
| Core-X spawns no X when hit by a sword | not yet | |
| Aria's descriptions, centred text, box colour by soul | not yet | The colour is very likely possible (the box's palette is in RAM while it is up): ASSUMED, to try |
| Attack while hanging (ladder, ledge) | not yet | |
| No slowdown in water | not yet | Built in section 32 as Aria with Skula moves him (walk 1.5 px a frame): probably too close to his walk on land to see. To measure |
| The menu | not yet | The lead chose an Aria-style page |

### 55.1 The Buer hop

- **Samus's rule, read** (mf `samus.c` `SamusBombBounce` and the mid-air ball pose): a bomb under the ball on the
  ground gives her `SAMUS_BOMB_BOUNCE_Y_VELOCITY` x 2 (4 px a frame up) and 1.25 px a frame toward a direction held;
  none in water without the Gravity Suit (`gSamusPhysics.slowed`). Her gravity (0.75 sub-pixel a frame per frame,
  `VELOCITY_TO_SUB_PIXEL` truncating) takes it 171 sub-pixels, **42.75 px** (INFERRED: summed from the code, not
  measured in Fusion).
- **His** (`soma.c` `hop_wanted`, `hop_begin`, and the slide branch): with Buer the equipped blue soul and MP over 0,
  R on the ground in the slide's body (crouched or sliding) starts the hop: up at 4.41 px a frame (`HOP_VY`, the
  speed that gives his gravity the same rise), 1.25 px a frame while a direction is held, the one-block body kept to
  the landing, then crouched where a ceiling keeps him down (or DOWN is held), else standing. Buer's own rule runs too:
  R brings its wheels and their MP upkeep (`combat.c` `guard_step`; R in that body never puts them away, R standing
  does). None in water without Skula, as hers. The mode's images only (`AOF_SAMUS_MODE`).
- **Measured** (`soma-fixes-1118` hop, Main Deck room 8; VERIFIED): DOWN, R: he rises **41 px** and lands where he
  began, in the slide's body all the way; the wheels on after it, both songs started; R standing puts them away. A
  lidded pocket built in RAM beside him (a ceiling three blocks over the floor, a one-block hole one block under it on
  his right, a wall under the hole): DOWN, R with RIGHT held puts him in the hole, crouched under its lid; an A jump
  with RIGHT from the same place does not (his upright body meets the ceiling). Mutation `hop` (`SOMA_MUT_NO_HOP`):
  FAIL, no rise, not in the hole.
- **Its reach** (INFERRED from the rise and section 16's survey): a hole whose floor is up to about two and a half
  blocks over the floor beside it. Of the survey's 80 lidded mouths, 25 have a drop of one or two blocks; the others
  are higher. Which of those Samus climbs with bombs and which with the Hi-Jump's ball jump was not looked at, and the
  hop was **not tried at the lead's Sector 2 spot** (where exactly it was is not known here).
- RAM: `struct Hop` at 0x030066A0-0x030066A2 (from lane B's unused reserve; `m3-heroes.md` 6). No patch site, OBJ
  tiles or palette row.

### 55.2 State at the commit

- Mutations of `soma-fixes-1118`: `caa`, `hop`, `sound`, `recharge`, each FAIL at its own step only (VERIFIED, run
  here; `caa` again after the swing was narrowed).
- The suite: 197 unit tests OK, 244 emulator checks PASS, none failed or skipped (VERIFIED, `make test JOBS=10`). The
  first run, before the swing was narrowed, failed six checks (55, the swing row); an A/B run with the old swing passed
  the three that were not plainly the swing's.
- `make samus-mode` SHA-1 909daa780d8f5e6c1e7d7ac29e40200f75624b5f, byte for byte the image `soma-fixes-1118` passes
  on (VERIFIED). `make demo` 44bd92799fc09d053d44cd148638aa1c690eb704: changed, as the demos carry the Soma unit (the
  swing, the X's HP, Mandragora, Buer's sound; the hop and the recharge text are the mode's only).
- Nobody has played this image.

## 56. The lead's third playtest notes (2026-11-19, overnight)

The notes in `00-lead-directives.md` (2026-11-19). Built in one batch as the lead asked of small fixes (55): probes in
`tools/spikes/soma-mode/notes_1119.py`, the new behaviour in `soma-fixes-1118`'s new steps (`tools/README.md`).

| Note | State |
|---|---|
| R again in a crouch with Buer on turns it off | Built. `soma.c` `hop_wanted(nw, crouched)`, `combat.c` `sc_buer_hop`, `guard_step`: from a crouch R hops only while the wheels are away; with them out it puts them away (no hop); in the slide's body R still hops with them out. Check step `hop` (crouch R: wheels off, no hop, still crouched; then R standing on and off); mutation `roff` fails it (VERIFIED). |
| Buer doesn't set off bomb pillars | Built. `combat.c` `pillar_touch`: a wheel's box touching a waiting pillar (sprite 0xA7, pose 1) does what mf `PillarIdle` does on a bomb's touch (its fields, sound 0x1C2; `sprites_AI/pillar.c`, read). Sector 2 room 11: the pillar extends and is solid, he stands on it (VERIFIED, probe and check step `pillar`; mutation `pillar` leaves it waiting). Pillars found in Sector 2 rooms 9, 11, 25, 42 and Sector 3 room 8 (VERIFIED, a scan of every door's room). |
| Zazabi doesn't grab him; Buer should free him | Not built. Fusion's grab holds Samus in its mouth until a bomb; giving Soma that state is a piece of its own (his body held, drawn, released by the wheels). For the lead to schedule. |
| The slug corpses after Zazabi can't be jumped on | Not reproduced. The Zoro cocoons (sprite 0x89, `SSC_SOLID`, mf `zoro_cocoon.c`) in Sector 2 room 30: dropped onto one's top, he lands and stays on it (VERIFIED, probe). From below or the side Fusion pushes the body off them, as it does Samus's. After the Kihunters leave, the husks (0x8A) are `SSC_NONE`, not solid for her either (read). The room is needed to go further. |
| The bat loses momentum at the change and back | Not changed: Aria does the same as measured on 2026-11-17 (29: the change drops a jump's velocity and the bat hovers; the change back is still 5 frames, then he falls), and the station follows it. The case the lead saw (a direction held? a run?) is needed to measure it again. |
| He stays stunned too long in a long fall or in water | Not changed; for discussion. His knock-back in the air lasts until he lands (`KNOCK_AIR`, Aria's rule, VERIFIED in `soma.c`), so a long fall or a slow sink keeps him in it. Options: end it after a fixed time in the air (the time to be measured on Samus's hurt pose, not measured here), or make it Zombie Officer's (its Aria effect not read here). |
| No bat in water; no panther in water | Built. `combat.c` `guard_step` refuses both while his lower probe is in a liquid; `soma.c` ends a bat that flies into one. Check step `wet` (the room given water as `soma-water` gives it): R with the bat does nothing, R+LEFT with the panther walks 28.5 px in 20 frames, not a dash; mutation `wet` fails it (VERIFIED). |
| Rahab's Sword and Mystletain have no sound | Not reproduced. Vanilla Aria plays 0xC9 and a voice for both, as for the Short Sword (their records +0x18, read; measured); on the station a swing of either in their own rooms (Sector 4 rooms 33 and 36) starts 0xC9 (VERIFIED, the sound counters). Whether it is heard over Sector 4's music was not checked. What was missing (the swing, a hit, the pickup) is needed. |
| The sword should break beam blocks (Sector 4's save room) | Built. `soma.c` `swing_clip`: every swing now acts at all three points of its front (crouched since 55). The lower points call Fusion only on a cell with a block (`acts_at`: a behaviour, or a tilemap clip such as a hidden tank's), so plain walls cost nothing: two calls on solid cells lost the MARS demo base a frame in `soma-swing-mars-demo` and lengthened `soma-boss-megax` past its budget (measured). Sector 4's save room (4/22, block (15, 8)): a jump swing now breaks it (before: not); a standing one from the floor did before too (VERIFIED, probe `ledge`). Swings now reveal hidden tanks (`soma-pickups-playtest` changed to expect it) and open hatches (`soma-swing` steps right before Bamboo Sword's air run). Check step `swing` (a standing swing breaks blocks at floor level and waist height); mutation `top` fails it (VERIFIED). |
| Serris's fight lags, more with the Slime | Not looked at. Needs a lag-frame count in Serris's room with and without the Slime to find the cost (the souls' per-sprite tests scale with Serris's many sprites: ASSUMED). |
| The panther doesn't always break speed booster blocks | Built. `soma.c`: the dash's probe is a frame's dash (4 px) further ahead. The walk's look-ahead put his speed to rest when the next move met a wall, so the probe, 1 px past his edge, stopped 1-4 px short of a column ahead and broke nothing (measured: Main Deck room 8, a column 3 blocks ahead, stopped 3 px short). Now a column, a waist block and a floor-level block break; dashing from right beside a floor-level block he still steps onto it instead (seen in the probe, not changed). Check step `panther`; mutation `panther` fails it (VERIFIED). |
| Text from the last pickup in the recharge box | Built. `pickups.c` `soma_pk_render`: the recharge text has a second line of spaces; with one line Fusion's box showed old characters on its second line, with or without a pickup before (seen in 55's screenshot). Check step `recharge` (the second line blank); mutation `oneline` fails it (VERIFIED). |

### 56.1 State at the commit

- Mutations of `soma-fixes-1118` new here: `top`, `roff`, `wet`, `oneline`, `pillar`, `panther`, each FAIL at its own
  step (VERIFIED, run here); the check unmutated PASS.
- The suite: 197 unit tests OK, 244 emulator checks PASS, none failed or skipped (VERIFIED, `make test JOBS=10`).
- `make samus-mode` SHA-1 23b346904246ceada7fa8972fda0bc8b3d1eef55, byte for byte the image `soma-fixes-1118` passes
  on (VERIFIED). `make demo` 659fb757077b161b2c7da16f79ad4deffa316730: changed, as the demos carry the Soma unit.
- Nobody has played this image.

## 57. The lead's fourth playtest notes (2026-11-19, answers to 56)

The notes in `00-lead-directives.md` (2026-11-19, the fourth). One batch as 55 has it: probes in
`tools/spikes/soma-mode/notes_1119b.py` (the cocoons), `bat.py` (re-run with new key scripts) and `elem_sound.py`
(new); the new behaviour in the check `soma-fixes-1119b` (`tools/README.md`).

| Note | State |
|---|---|
| A jump from a Zoro cocoon gains no height | Built. Fusion's `SpriteUtilSamusStandingOnSprite` (mf `sprite_util.c`, read) puts the body back on a sprite's top unless its y rose since the frame began, which it reads from `gSamusDataCopy` (0x03001270); Samus's `SamusCopyData` fills it at the start of her update and nothing filled it for him, so a stale copy cancelled jumps where his y was below it. Now `soma.c` `soma_update` copies `gSamusData` there first, as hers (the only other reader is that y test: read). Sector 2 room 46 (the shaft after Zazabi): of its seven cocoons, two he stood on gave a rise of 0 before, 207 and 208 units after (one other is under a ceiling 20 units over his head: 21) (VERIFIED, probe and check step `cocoon`; mutation `copy` fails it). Room 30's cocoon worked before only because the stale y was below it there. |
| I-frames until he lands and has control | Built. `soma.c` (after `placed:`): while an air hit's knockback runs (to his landing and the landing's 28 + 6 frames) Fusion's invincibility timer is kept at 2 at least; it then runs out within 2 frames. On the ground the hit's 50 frames are unchanged. Room 46, its longest clear column (25 blocks): a knockback of 85 frames (51 in the air) never reaches 0 (VERIFIED, check step `fall`; mutation `iframes`: it reaches 0 in the landing). Zombie Officer stays a yellow soul (the lead). |
| The 5-frame hold at the change back feels wrong | Changed. Re-measured in Aria (`bat.py`, room of arrival 0x8001): with no direction held the change back is still for 6 frames (as built); with LEFT or RIGHT held he goes on across at 2 px a frame through it (animation 30) and walks on at 1.5 at once; UP and DOWN stop either way. The change in: the R frame moves by what he had (a walk's 1.5, a jump's rise), then the bat flies at 2 px a frame in the held direction through its animation 29; a jump's rise ends at once (built before as slowing by 0.25 a frame). 2026-11-17's measurement had no direction held. `soma.c` `bat_frame` does both now (his own body meets walls in the change back). Check step `bat` (Main Deck room 8, LEFT held: 8 units a frame through the change back; mutation `bat`: still). |
| Rahab's ice and Mystletain's holy hit sounds | Built. Aria's rule (cvaos `sub_0806B7D8`, 0x0806B956-0x0806BA1C, read): a hit's song is entry n of the table at 0x08526D0C (u16 at +2): Holy 6 (166), else the highest of Dark 5 (160), Thunder 4 (168), Water 3 (165, ice), Flame 2 (161); a Slash weakness 1 (158), otherwise 0 (164). The enemy's weak elements choose first; a hit all of whose elements it resists keeps 0. Measured in Aria on 00-03's zombies (`elem_sound.py`, all on player 3): Mystletain 166, the Short Sword 158 and Rahab's Sword 158 (zombies are weak to Slash). Rahab's Sword is Slash + Water (0x5), Mystletain Slash + Holy (0x21) (records +0x10, read). `sound.c` `SOMA_SND_ELEMENT` from `soma.c` `swing_hit`: the weapon's own elements choose (the station's enemies have no weaknesses or resistances yet; the lead will set them by sector), and only n of 2 or more plays: a plain hit keeps the station's own sounds. Check step `element` (a Hornoad: 166, 165, none for the Short Sword; mutation `element`). |
| Zazabi's grab and the bomb's release | For discussion (57.1). Not built. |
| His menu | The next high priority (the lead): a soul-swapping screen as close to Aria's menu as possible. Not begun. |

### 57.1 Zazabi's grab in Fusion (read: mf `zazabi.c`, `sprite_util.c`, `projectile.c`, `samus.c`)

- **The grab.** While Zazabi falls with its mouth open, the mouth's front part is `SSC_ZAZABI_CAN_GRAB` (in its
  phases at 100, 80 and 60 health; not in its last, at 40). Touching it asks `SPOSE_GRABBED_BY_ZAZABI` of Samus; the
  part then hurts on touch and ignores her for 15 frames. While it falls she is held in the mouth (her position the
  part's, 32 units lower).
- **Eaten.** Landed with her held, Zazabi runs its eating steps: every 8 frames 1 energy and 8 frames of invincibility,
  a chewing sound every 16.
- **The release.** The grabbed pose takes B as the morph ball does: with bombs she lays one. A bomb's blast touching her
  while held sets Zazabi's flag (`gBossWork0`), and it spits her out: a bomb bounce away from its middle, 20 frames of
  invincibility. Nothing else frees her; without bombs she is eaten until her energy is gone (INFERRED: its last eating
  step waits for the flag only; not run). Vanilla Fusion gives bombs before Zazabi.
- **Soma now.** `soma.c` drops the grab request (a pose with no meaning for him), so the open mouth only hurts him and
  Zazabi, landing with nobody held, goes back to its idle (INFERRED from the code; not run).
- **What building it takes** (a proposal, ASSUMED about 0.3 aw): honour the request as a held state (his body pinned to
  the mouth as hers, his HP taken at Fusion's rate on his scale), and let Buer's wheels coming out (R) set the flag as
  a bomb's blast does, Zazabi then spitting him with a knockback-like bounce and 20 frames of invincibility. Questions
  for the lead: Buer alone, or also his other attacks? Without Buer (the seed may give it after Zazabi: its spot is
  Fusion's bombs, the Sector 2 data room), a way out (a time limit, mashing) or a death as Samus's? Drawn inside the
  mouth, or hidden?

### 57.2 State at the commit

- `soma-fixes-1119b` PASS; its mutations `copy`, `iframes`, `bat`, `element` each FAIL at their own step (VERIFIED, run
  here).
- The suite: 197 unit tests OK, 245 emulator checks PASS, none failed or skipped (VERIFIED, `make test JOBS=10`).
- `make samus-mode` SHA-1 8518cf7395502961b332d9734abf101e8df6d9d1, byte for byte the image `soma-fixes-1118` and
  `soma-fixes-1119b` pass on (VERIFIED). `make demo`: changed, as the demos carry the Soma unit (the hash first written
  here, 3e771812..., is the title art's, misread from the build's report; corrected 2026-11-19, `m9-soma-menu.md` 5.2).
- Nobody has played this image.

## 58. The lead's playtest notes during the menu work (2026-11-19)

The notes in `00-lead-directives.md` (2026-11-19, "playtest notes during the menu work"). Five of the seven are built here,
in one batch as 55 has it; the other two (his stat values on the menu, the potion's sound) belong to his Aria-style menu
(`m9-soma-menu.md`), built in another session. Probes in `tools/spikes/soma-mode/notes_1119c.py` (`rooms`, `damage`,
`box`, `swingblock`, `bluex`); the new behaviour in the check `soma-fixes-1119c` (`tools/README.md`).

| Note | State |
|---|---|
| B.O.X. is hit from the side "via phase through"; only from above, as for Samus | Built. B.O.X. (Sector 3 room 23; B.O.X. 2 is Sector 6 room 16, read from the rooms' sprite lists) comes out with `gEventCounter` at its rumble (39; measured on the MARS base). Its weak point is its centre part (`SSPRITE_BOX_PART` slot 6), weak to the charge beam and missiles only (mf `sprite_data.c`, read): his heavy weapons and his red souls hurt it, a plain sword never did. It sits between its two front leg covers, immune to projectiles, which reach higher than the centre (measured: covers 144 sub-pixels tall beside a centre 112 tall, their tops over its top most frames; the brain and the launcher over it are passed by or immune to projectiles). Fusion's shots meet sprites in draw order and every beam and missile stops at the first it touches (mf `projectile.c` `ProjectileCheckHittingSprite` and the hit handlers, read), so from the side the covers take Samus's shots. His blade and his souls met every sprite in their box: the covers refused the hit (immune) and the centre behind them took it. Now `boss.c` `boss_shielded` (from `soma.c` `swing_hit` and `combat.c` `attack_box`): a sprite in the box is hidden when a sprite the box also meets, solid for or immune to projectiles, starts nearer to him across (the way he faces; a thrown soul's way away from him) and covers, top to bottom, the part of the hidden sprite the box meets. Check step `box` (the Broadsword held in the air beside B.O.X.): from the side through the left cover the centre takes 0 (mutation `shield`: 10); with the blade meeting only the centre's top it takes 10 (VERIFIED). **Reading:** the rule is Fusion's for every armoured sprite, not B.O.X.'s alone; B.O.X. 2 has the same parts (mf `box_2.c`, read) and was not run. |
| Enemy damage is unbalanced and must answer his DEF | Built, **provisional, for the lead**. Before: 2 x Fusion's figure - DEF (47). Fusion's contact figures barely grow from area to area (the median enemy kind 42 to 63 in every area) and spread from 3 to 120 inside one; Aria's enemies' ATK grows by area (the Corridor's median 14, the late castle's 52) and spreads less (VERIFIED: the spike's `damage`, Fusion's placed enemies in every room list against Aria's placed enemies by area, the pairs of `SOMA_EXP_PER16`). A new Soma (DEF 11) took 19 to 181 in the Main Deck, where the Corridor's enemies take 1 to 43 of him. **The rule chosen:** a sprite's figure is read as an Aria ATK by its area: the area's lowest, median and highest enemy figure map onto the lowest, median and highest ATK of the castle areas it stands for, straight lines between (proportional below the lowest, above the highest), then Aria's own 2 x ATK - DEF, at least 1 (`numbers.h` `SOMA_DMG_IN_KNOTS`, `life.c` `soma_damage_in`). Bosses keep their rule (49). What it gives (the spike, INFERRED from the rule; lowest / median / highest kind): see the table below. Check step `damage` (a Zebesian, figure 94, in the Main Deck): 41 at DEF 11, 22 at DEF 30 (before 177 and 158; mutation `dmg`). The checks that compared a hit with 2 x figure - DEF (`soma-life`, `soma-balance`, `soma-souls-stats`) now use `soma_damage_rule.py`, which reads the knots from `numbers.h`. |
| Frozen blue X: too little damage, a buzzing sound; hold him as they do Samus; stop when his weapon hits them | Built. Samus, measured (MARS base, no Varia, a blue X spawned beside her in Main Deck room 8): it sticks to her and takes 3 energy a frame for 23 frames (99 to 30) while she runs on, then asks a hurt: knocked back (pose 0x11, 19 frames pushed back, then in the air until she lands: 34 frames without control). With Soma, measured before: the drain lowered Samus's energy for good (99 to 33) and cost him 1 HP (`soma.c` took a new measure of her energy every frame, so only the last frame's 3 counted); with her energy near 0 (poked to 8) Fusion asked a hurt on every drain frame and his hit song and voice started twice a frame for 20 frames: **the buzz** (VERIFIED). Now (`life.c` `struct Drain`, `drain_step`, `soma_drain_cost`): what a sprite takes from her energy itself (the blue X; also Zazabi's and Yakuza's constant damage, the SA-X's ice beam) is summed while it goes on and charged to him by the rule above as one hit, a part each frame; her energy is put back every frame. One hurt at its end: his flinch on the ground (27 frames without control), his knockback to the landing in the air. A swing or a soul that meets a blue X sets its stun timer as Fusion's beam does to a sprite it cannot hurt (`boss.c` `boss_not_weak`), and the blue X's own code stops it (pose 8) for 240 frames after (mf `blue_x.c` `BlueXCheckStun`, read). Check steps `drain` (Main Deck: her energy 99 again every frame, at most 3 under it; his HP down by the rule's figure for 69, 22 at DEF 11; one hurt, two songs; the flinch after; mutation `drain`: 1 HP and her energy left at 33) and `stun` (pose 8 at once, still for 60 frames; mutation `stun`). In Sector 6, where the blue X are before Mega-X, a drain costs 162 at DEF 11 and 143 at DEF 30 (INFERRED from the rule). **Reading:** "immobilize him as they do Samus" is read as her knockback at the drain's end (she is not held during it: measured); the stun is the blue X's only (other sprites a swing cannot hurt are passed as Aria's blade passes them). |
| A swing doesn't break a beam block at once or every time | Built. Blocks followed stage 4's box at three points of its front inside its window (`soma.c` `swing_clip`), not the blade drawn. Measured (`swingblock`: a shot block at each spot, standing, crouched, in the air; eight weapons): the drawn blade's box (Aria's, `weapons.c` `sw_box`, the one sprites meet) covered a block two frames before it broke (the Knife, the Short Sword, Vjaya, the Handgun at waist height), up to eight frames (the Broadsword in the air, two blocks ahead), or for the whole swing without breaking it (the Bastard Sword and Vjaya two blocks ahead, the Broadsword at his feet, the Spear in the air). Now every frame the blade's box is live, each cell it covers that holds a block or a tank is acted on (Fusion's `ClipdataProcess`, `CAA_BEAM`; `soma.c` `blade_cell`: mf behaviours 16-52, or a reforming block's or a tank's tilemap clip); a box the same as the frame before's is not gone over again; stage 4's points stay for what they reach beyond it (hatches, blocks past the blade), not again for a cell the blade did that frame. After: for the Knife, the Bastard Sword, the Broadsword and the Spear every block the blade covers breaks on the blade's first frame over it (VERIFIED, the probe). Check step `swing` (Vjaya: a block 160 sub-pixels ahead, past stage 4's reach of 156, breaks on the blade's first frame; the Knife one block ahead likewise; mutation `blade`: Vjaya's never breaks). |
| Mega-X: any weapon; knocked back as by her charged beam; its spines answer his hits | Built. Mega-X (`SSPRITE_MEGA_X`) and its eight shields (`SSPRITE_MEGA_X_SHIELD`) are weak to the charge beam only, which only his heavy weapons counted as (`m8-soma-bosses.md` 8.3). `boss.c` `boss_any_weapon`: against them any weapon of his counts as a charged beam. Through Fusion's `ProjecileDealDamage` a hit of more than 3 sets the stun timer 17, on whose 16 Mega-X plays its hurt sound, turns immune for 60 frames and sets the Varia Core-X's speeds that throw it away from the hero (mf `mega_x.c`, read): the knockback of her charged shot; a shield (1 health) is destroyed as by her charged shot. Check step `megax` (Sector 6 room 13, the Knife: Mega-X 100 to 93, stun 16 seen, the knockback speeds 0x50 set; the shield the blade meets destroyed; mutation `megax`: nothing). "Any weapon" is any of his Aria weapons. **His red souls too** (the lead, 2026-11-19, after the batch: "Allow red souls to damage Mega Core X as well"): `combat.c` `attack_box` lets a red soul hurt Mega-X and its shields by its own figure on the boss scale (the spear 10, what Samus's missile takes); check step `megax`'s soul part (a spear from beside it: Mega-X 85 to 75, stun 16 seen; mutation `souls` fails it only, VERIFIED). **Reading:** the shields too, as for his weapons; the blue souls keep Fusion's weaknesses. The seed generator has no rule asking for a heavy weapon before Mega-X (read), so nothing changes there. |
| His stat values on the menu; the potion's sound | Not here: his menu's (`m9-soma-menu.md`), another session. |

The damage rule, what each area's lowest, middle and highest enemy kind costs him (the spike's `damage`, the kinds placed
in the area, bosses left out; INFERRED from the rule):

| Area | DEF 11: before | DEF 11: now | DEF 30: before | DEF 30: now | The castle areas' own, DEF 11; DEF 30 |
|---|---|---|---|---|---|
| Main Deck | 19 / 145 / 181 | 1 / 29 / 43 | 1 / 126 / 162 | 1 / 10 / 24 | 1 / 17 / 43; 1 / 1 / 24 |
| Sector 1 | 1 / 73 / 189 | 1 / 23 / 53 | 1 / 54 / 170 | 1 / 4 / 34 | 1 / 23 / 53; 1 / 4 / 34 |
| Sector 2 | 5 / 77 / 161 | 15 / 39 / 95 | 1 / 58 / 142 | 1 / 20 / 76 | 15 / 39 / 95; 1 / 20 / 76 |
| Sector 4 | 9 / 79 / 229 | 27 / 57 / 119 | 1 / 60 / 210 | 8 / 38 / 100 | 27 / 59 / 119; 8 / 40 / 100 |
| Sector 3 | 45 / 89 / 145 | 1 / 73 / 119 | 26 / 70 / 126 | 1 / 54 / 100 | 1 / 73 / 119; 1 / 54 / 100 |
| Sector 6 | 1 / 85 / 109 | 45 / 93 / 139 | 1 / 66 / 90 | 26 / 74 / 120 | 45 / 93 / 139; 26 / 74 / 120 |
| Sector 5 | 1 / 101 / 229 | 13 / 96 / 159 | 1 / 82 / 210 | 1 / 77 / 140 | 13 / 93 / 159; 1 / 74 / 140 |

- **RAM:** `struct Drain` 0x030066A4-0x030066B3 and `struct Fx` 0x030066B4-0x030066C7 (with the blade's last box),
  from lane B's unused reserve (`m3-heroes.md` 6). No patch site, OBJ tiles or palette row.
- **The frame on the MARS demo base.** Each ordinary frame of his now compares Fusion's energy with the drain's mark
  (`life.c` `soma_life_frame`: nothing more unless it changed); the shield test runs only for a sprite the attack would
  hurt or stop; the blade's pass skips air first. To pay for these, `boss.c` `boss_attack` no longer searches the 24
  sprite slots for Zazabi outside Sector 2 (its only area; it ran on every swing frame). `soma-boss-zazabi` PASS after
  it (VERIFIED).
- **The checks that poke her energy:** `soma-life` (H2) writes Samus's energy to 20 to show it does not decide his hit;
  it now writes the drain's mark too (`life.c` `struct Drain` +4), as its poke is not a sprite's drain.
- **Not done:** with Samus's own energy under 30 when he arrives, `life.c` `kit_arrival` sets Fusion's low-health flag
  from her record, and Fusion's alarm would sound while he plays (INFERRED from mf `samus.c`
  `SamusCheckPlayLowHealthSound`; not run). The blue X's drain no longer lowers her energy, so it no longer leads there.

### 58.1 State at the commit

- `soma-fixes-1119c` PASS (about 20 s); its mutations `blade`, `dmg`, `drain`, `stun`, `shield`, `megax`, `souls` each
  FAIL (VERIFIED, run here on the final code): each at its own step, but `dmg` also fails `drain` (the drain is charged
  by the same rule) and `megax` also the soul part (`boss_any_weapon` serves both).
- The suite (`make test JOBS=10`): 197 unit tests OK, 245 of 246 emulator checks PASS, **`soma-weapon-gfx-mars-demo`
  FAILS**, none skipped (VERIFIED; the check's soul part was made to press the throw again after this run, check only).
- `make samus-mode` SHA-1 dbbc786bd02ba599b5ff57b2d9141bc6f56fa605, byte for byte the image `soma-fixes-1119c` passes
  on (VERIFIED). `make demo` 05827ce7371cc220e1d71ce2b2676f19830b7643: changed, as the demos carry the Soma unit.
- Nobody has played this image.

### 58.2 The known failure: `soma-weapon-gfx-mars-demo` (committed so, the lead's word)

The check compares the station's weapon picture with Aria's frame by frame; on this batch Claimh Solais (a heavy
weapon, its turned picture computed in software, `weapons.c` `turn32`) shows a frame **ahead** of Aria's on the MARS demo
base (C 25 and C 25 crouched). Measured (`tools/spikes/soma-mode/notes_1119c.py lag`: Fusion's frame counter per
emulator frame, the playtest image, MARS demo base):

- Claimh Solais already overruns the frame with the code before this batch: a standing swing lags 7 times in Sector 1's
  tube room and 10 times in Main Deck room 8, crouched 1 and 8; this batch's code the same counts (VERIFIED, both).
- The check passed before because the station lagged on the swing's first frame, which lines Aria's picture (shown a
  frame later than the station draws it without lag) up with the station's. Whether that first frame lags follows where
  code lands in the ROM, not how much runs: the code before this batch with this batch's `life.c` alone fails; that
  `life.c` with its new per-frame compare taken out but its function kept linked fails; without the function it passes;
  `turn32` at the same address offset passed in one build and failed in another (VERIFIED, eleven builds). A
  output-identical speed-up of `turn32` (words outside the part not sampled) made the vanilla base's check fail the same
  way, the station a frame ahead (tried, not kept).
- So any code added to the Soma unit can flip it (his menu's `amenu.c` links first and moves everything after it).
  **A piece of its own:** draw the heavy weapon's picture a frame after its computation on purpose, as Aria shows it,
  instead of through a lag, and make `turn32` cheaper; then the check holds whatever moves.

**Resolved (2026-11-19, `m8-soma-weapons.md` 18).** Measured on the check's own image and runs, the reading above was not
right: without a lag the station shows Aria's turn step on Aria's frame (vanilla: equal on every frame, no lag in the
swing), and the MARS demo base failed because the press frame lagged, which put the station a frame **behind** Aria
from the next frame on (VERIFIED, `tools/spikes/soma-weapon-timing/timing.py`). So nothing was shifted on purpose: the
lag was removed. The turn and the unpack run as ARM code from IWRAM 0x03006840-0x03006BFF, a turn already in the buffer
is not made again, and a heavy weapon's first parts are unpacked before the press. Both checks pass, also with 0x126
bytes added to `amenu.c` and with 0x80A bytes added to `soma_gfx.c` (each tried, then removed). The heaviest swing frame
has about 20 scanlines spare on the MARS demo base. The lag probe above, before against after: Main Deck room 8 10 and 9
lags, the tube room 7 and 1; after, 0 in all four (VERIFIED).

## 59. The Super Missile souls, Mandragora as a power bomb, Zazabi's grab (2026-11-19)

The lead's decisions in `00-lead-directives.md` (2026-11-19: "advanced souls break Super Missile Gerons", "Mandragora as
a power bomb", "Zazabi's grab for Soma"), built after his menu (`m9-soma-menu.md`). Check `soma-fixes-1119d`; spike
`tools/spikes/soma-mode/zazabi_grab.py`.

| Decision | State |
|---|---|
| The 17 advanced red souls hurt Super Missile Gerons | Built as a rule. `combat.c` `red_weak`: a red soul's hit carries Fusion's super-missile weakness (mf `WEAKNESS_SUPER_MISSILES`) besides the missile's when the soul is one of the lead's 17 (Aria's bytes 30 Disc Armor, 31 Nightmare, 35 Werejaguar, 36 Weretiger, 39 Beam Skeleton, 40 Skull Millione, 41 Giant Skeleton, 42 Gladiator, 43 Demon Lord, 44 Flame Demon, 45 Lightning Doll, 46 Valkyrie, 47 Bomber Armor, 48 Red Minotaur, 49 Legion, 50 Balore, 53 Killer Mantle: name string 0xE2 + byte, read). The Super Missile Gerons (sprites 0x78-0x7F, 90 health) are weak to super missiles, power bombs and the speed booster, not to missiles (mf `sPrimarySpriteStats`, read), so no other red soul hurts them. Their worth stays their own. **None of the 17 throws anything on the station yet** (`m8-soma-souls.md`: each a piece of 0.1-0.4 aw; UP+B swings his weapon meanwhile), so the Gerons are not yet breakable in play; the rule is in the one path every red soul's hit takes (`spear_hits`, `sc_red_hits`), so each soul has it when it is built. The check carries it by a Winged Skeleton spear whose soul is set to Balore in flight: 90 to 0 (VERIFIED; mutation `super`: untouched). Shadow Knight (blue) is not built either (`m8-soma-souls.md`: his shadow fighting beside him, 0.40 aw). |
| Mandragora as a power bomb | Built. `combat.c` Mandragora's scream: Fusion's power bomb's 50 a hit (mf `ProjectilePowerBombDealDamage`, read: 0x32) to a sprite weak to power bombs, once a throw, from a boss's sprite too; before, its red-soul worth (88.4 on the missile scale for a new Soma). A Hornoad at 400 loses exactly 50 once (VERIFIED; mutation `pb`). Super Missile Gerons are weak to power bombs, so Mandragora hurts them: two screams (INFERRED from their 90). |
| Zazabi grabs him; only Buer frees him; without Buer he dies; drawn in the mouth | Built. `soma.c` `soma_set_pose`, `zaz_held`, struct Zaz (0x03006790, `m3-heroes.md` 6), `life.c` `soma_life_drain`. Fusion's grab request (`SPOSE_GRABBED_BY_ZAZABI`, 0x3C) is honoured: he is held where Fusion puts him, crouched, Fusion's pose kept, so Zazabi goes on as with Samus (57.1). The energy its eating takes from her (1 every 8 frames) is charged to his HP by 58's drain rule (`life.c` `soma_drain_cost`: summed while it goes on, through his DEF) and put back; his HP run out is Fusion's death. (Before the merge with 58 this batch charged 3 HP a point itself; that was removed for 58's rule.) R with Buer (MP permitting, `combat.c` `guard_step`) is the bomb's blast: `gBossWork0` set, Zazabi spits him, and its `SamusBombBounce` throws him by Aria's air knockback forwards the way Fusion throws her, with the air-hit invincibility to his landing. Nothing else frees him. Measured in Sector 2 room 18 (`soma-fixes-1119d`, after the merge): grabbed with Fusion's pose 0x3C; 150 frames held: HP 300 to 281, her energy 99 kept; R with Buer: spat after 23 frames; a second grab without Buer at HP 7: his death after 17 frames (VERIFIED; mutation `grab`: never grabbed). Drawn: he is drawn where Fusion puts Samus and in her place in the draw order, so he shows in its mouth while it falls holding him and is hidden by its body once it lands (seen in the spike's screenshots); that it hides Samus the same way is INFERRED (not measured). |

### 59.1 State at the commit (merged with 58's branch)

- `soma-fixes-1119d` PASS; its mutations `super`, `pb`, `grab` each FAIL at their own step (VERIFIED, run here before
  the merge; after it the check passes again with its held step reading 58's drain rule).
- Checks changed for the decisions: `soma-redsouls` and `soma-balance` (both bases) now want Mandragora's 50;
  `soma-boss-zazabi`'s fight frees him with Buer when Zazabi grabs him (6 grabs in its fight, Zazabi dead after his ten
  hits).
- 58's branch (`refs/heads/claude/jolly-moser-e4c7cf`, 173f664) merged here at the lead's word (2026-11-19): the code
  merged without conflict; the documents' counts and section numbers were joined (this section was 58 on its own
  branch); this batch's own charge for Zazabi's eating (3 HP a point) was removed for 58's drain rule, which already
  charged it first.
- The suite on the merge: 197 unit tests OK; 247 of 248 emulator checks PASS; `soma-weapon-gfx-mars-demo` FAILs, as
  recorded in 58.2 (it follows where code lands, `m9-soma-menu.md` 2).
- `make samus-mode` SHA-1 9e136f1e69cc3cb0a25d1537fc0d042ea920b436, byte for byte the image `soma-menu` and
  `soma-fixes-1119d` pass on in that run (VERIFIED); `make demo` 61b65566836a4d4c87945c6c36bfbe7d9db4e094.
- Nobody has played it.

## 60. The lead's playtest notes after the menu (2026-11-19)

The notes in `00-lead-directives.md` (2026-11-19, "playtest notes after the menu"). Built here: the alarm, the blue
souls, Galamoth and the blue X; his menu's two notes went to the menu's session (`m9-soma-menu.md`); the element hit
graphics are not built yet (60.1). Check `soma-fixes-1119e` (`tools/README.md`); probes in
`tools/spikes/soma-mode/notes_1119c.py` (`bluex` with `GAL=1`).

| Note | State |
|---|---|
| Blue souls as damage for enemies and bosses | Built. `combat.c` `blue_touch`: Buer's wheels and Black Panther's dash hurt every sprite some weapon of Samus's hurts (any of Fusion's weaknesses but freezing), bosses on their scale (`boss.c` `boss_k`), no longer only those weak to the gate the soul opens (48). A sprite with no weakness (the blue X, Zazabi's body) or immune still takes nothing. **Reading:** the Giant Ghost and the Giant Bat stay harmless (Aria's measured, 48). Check step `blue` (a Mimic missile tank, weak to missiles only, beside him at a wheel's height: 5 hits in 150 frames; mutation `blue`: none). |
| His menu: a category's items only after A; the cursor on the last used | Not here: the menu's session, the lead's words forwarded (`m9-soma-menu.md`). |
| Sprites invisible after his menu (the Gadora, the blue X) | Not here: the menu's session, the lead's words forwarded. |
| The low-health alarm plays all the time; only under 30 HP | Built. Fusion's alarm (mf `SamusCheckPlayLowHealthSound`: song 0x8D every 16 frames while `gEquipment.lowHealth`) followed Samus's flag, which her energy sets (its HUD at an energy change, `life.c` `kit_arrival` from her record). Now Samus's function table word for it (0x0828FD14, patch `soma-low-health`, every base) leads to `life.c` `soma_low_health`: with Soma the hero the flag is his HP under 30 for the call, hers put back after. Check step `alarm` (her flag on, his HP 300: no alarm in 70 frames; his HP 20: 4; mutation `alarm`: 5 with her flag at HP 300, the lead's "permanently playing", VERIFIED). Why her flag was on in the lead's play was not looked for: with this it no longer matters while he plays. |
| A weapon's element shows its hit graphic (Rahab's ice puff) | Built after this commit, on the lead's word (63); read in 60.1. |
| With Galamoth the blue X avoid him; absorbed for health, not held | Built. Galamoth is his Varia Suit (33). Fusion's blue X read Samus's Varia bit (mf `blue_x.c`): with it the absorption takes nothing and asks no hurt, gives 30 energy with its own sprite and sound, and on MARS the blue X flee (MARS's `story-flags.s` puts the Varia bit in place of `EventCheckAfter_ReachedTopOfRoomAfterVaria`, read). The blue X's entry of the primary sprites' AI table (0x0879A46C, patch `soma-blue-x`, every base) leads to `xpar.c` `soma_blue_x`: with Soma the hero and Galamoth on, Fusion's own AI runs with the Varia bit set and her energy at 0, what it gives is his (1 HP an energy unit, as an X's), her kit is put back after the call. Check step `galamoth` (one spawned 50 px away flies off; one held on him: HP 200 to 230, no hurt, her energy 99 and suit byte unchanged on every frame; mutation `galamoth`: it comes to him and drains, VERIFIED). On the vanilla base the flee follows Fusion's event, not the bit (INFERRED; the Soma mode is MARS-based). |

### 60.1 The element hit graphics, read (built in 63 and 64)

Aria's hit (cvaos `sub_0806B7D8`, after its `PlaySong`): `sub_0806B658` takes the point between the weapon's and the
enemy's boxes, and `EntityCreateInRange(0x49, 0xCF, sub_0806B5DC)` makes the effect there (+0x42, +0x46), its element
index n at +0x14 and +0xB, a random flip (+0x58 bit 6). `sub_0806B5DC` loads the graphics 0x081C15F4 into a slot
(`sub_0803AFB8`), gives it the sprite 0x0820ED60 (`sub_0803B924`, the palette offset table[n] byte 1) and the animation
table[n] byte 0 (`sub_0803F2C8`), and deletes itself when the animation ends (read). The sprite has the weapons'
layout (`weapons.c`: +4 frames, +12 animations); table 0x08526D0C by n: plain 0 animation 7 row 8, Slash 1: 13 row 8,
Flame 2: 1 row 7, Water (ice) 3: 15 row 6, Thunder 4: 16 row 6, Dark 5: 20 row 7, Holy 6: 22 row 6 (read from the ROM).
To build: Aria's effect measured in the castle per element (frames, tiles, palette rows 6-8 and where their colours
come from), OBJ tiles and a palette row on the station (`m3-heroes.md` 6), the drawing from `swing_hit`, and a check
comparing pictures with Aria's as `soma-weapon-gfx` does.

### 60.2 State at the commit

- `soma-fixes-1119e` PASS (about 20 s); its mutations `alarm`, `blue`, `galamoth` each FAIL at their own step
  (VERIFIED, run here).
- The suite (`make test JOBS=10`): 197 unit tests OK, 248 of 249 emulator checks PASS; `soma-weapon-gfx-mars-demo`
  FAILS, 58.2's known failure (its fix, Claimh Solais's turn from IWRAM, is on its own branch and not in this one).
- `make samus-mode` SHA-1 a95d063fa3ee5138b43a2165117b275dafe5c184, byte for byte the image `soma-fixes-1119e` passes
  on (VERIFIED). `make demo` 690cefa98eccdd915788c9c8771ae1a87fc4057e.
- Nobody has played this image.

## 61. Catoblepas and Cockatrice, the station's Ice Missiles (2026-11-19)

The lead's decisions in `00-lead-directives.md` (2026-11-19: "His Ice Missiles: Catoblepas and Cockatrice" and "The Ice
Missiles' place gives him Undine, Catoblepas and Cockatrice"): on the station what their stone catches is frozen as
Fusion's Ice Missiles freeze it, and he can stand on it; the Ice Missiles' spot gives the two with Undine. Code
`src/soma/souls.c` (the two souls), `combat.c` (`ON_FREEZE`, the hooks), `soma.c` (`soma_breath_ok`, the breath's
hold), `soma_gfx.c` (his animation 53); placement `tools/soma_pickups.py` (`ice_souls_to_data_room`) and
`seeds/soma-pickups.json`; check `soma-stone`; spike `tools/spikes/soma-souls/stone.py` (outputs in
`build/soma-combat/stone-*/`). In the castle nothing changes: the two keep Aria's own stone (the recording session's
**Reading**, not yet confirmed by the lead; no castle code was touched).

### 61.1 Aria, measured and read

How: `stone.py` on the soma-combat lab's image (New as Soma, the soul owned and equipped by a poke of his player block,
a hand-over to the room of arrival 0x8001, 40 frames walking LEFT, then a key script; per frame every new entity, his
state and animation, MP, Aria's OAM with its affine bits and matrices; tiles and colours found in the ROM at chosen
frames). VERIFIED by those runs unless said; "read" is cvaos (`SkillCockatriceUse` 0x0802968C, its eye `sub_08029568`,
its drawing `sub_0802DBD0`; `SkillCatoblepasUse` 0x08030E64, its clouds `sub_08030D6C`; the matrix `sub_0803E058`,
`sub_0803E968`, `sub_0803E86C`, `sub_0803E8FC`; the move `sub_0806D3D8`).

- **Cockatrice** (red byte 22; its record: 24 MP, one at once, multiplier 134). UP+B: MP 80 to 56. A beam entity at 8 px
  in front of him and 26 px above his feet, his own fraction kept (164.25 for his 172.25), following him each frame,
  for 32 updates (its +0xD counts 32 down; it goes at the 33rd): its angle 0x5840 on the press frame thrown left
  (0x27C0 right), 64 a frame toward the level, 0x6000 (0x2000) at the last. Each update its 16 x 16 box is at one
  point of eight along the beam, (32 - age) & 7 steps of Aria's 32 px step (32 cos, 32 sin of the angle, whole pixels
  toward 0): read, and the box bytes measured on every frame agree. Aria keeps the box's offset in a signed byte, so
  the two farthest points wrap off the beam (point 7 thrown left measured as bytes 122, -82, not -134, 174: INFERRED
  from the bytes that the hit there lands off the beam; not measured with an enemy). Its wait for the red souls is 60
  frames (`sub_08042A54(1, 0x3C)`, read): once a throw. Its picture: an eye (the entry's sprite, animation 0, at the
  beam's whole pixel, never flipped: 34 frames of 9 cells, its last frames gone with the beam) and eight 32 px pieces
  of one 32 x 32 cell (soul graphics entry 27, column 12; its rows 0 and 3 blank, rows 1 and 2 one tile each, the same
  along the beam), an affine entry each with one matrix: Aria's for the angle, squashed across by s = sin((32 - age) /
  64 turn) (`sub_0803E058`: pa cos, pb sin, pc -sin / s, pd cos / s through its own reciprocal and product), placed by
  the forward matrix [cos, -sin, s sin, s cos] (so the squash moves the pieces too) from the beam's place lowered by 8
  - 8s. Measured: matrix 0 on the 32 frames after the press, -143, 211, -27007, -18303 on the first (s = 0) to -179,
  182, -950, -934 on the last thrown left; the pieces' places on every frame (`soma-stone` holds the tables). Its sound:
  Aria's 0xCD for the beam's life (read).
- **Catoblepas** (blue byte 9; its record +4 15, +5 1: held). With R held on the ground he breathes: Aria's state 10
  and animation 53 from the first frame; LEFT, RIGHT, DOWN, A, B and UP+B do nothing meanwhile (no move, turn, crouch,
  jump, swing or throw); from a crouch he stands into it; from a walk he moves one more step (by his stored speed) on
  the next frame and stops; during a swing it waits for the swing's end; in the air nothing happens and on landing
  with R held it starts that frame. MP: 1 every 4 frames from the 4th frame (60 / 15); at 0 it ends, and comes back
  on the frame MP returns with R still held. Letting go of R: the breath and every cloud end that frame; his animation
  stays 53 that frame and the next. A cloud every 5 frames from the first (its emitter's +0xD), 16 px in front of him
  and 28 px above his feet (whole pixels), its speed 1.5 px a frame forward plus his own (a cloud made while walking:
  -3.0156 measured) and 0.5 px down plus 0, -0.125, 0.125 by turns (Aria's table at 0x080E1A64, read), each frame 1/64
  px a frame faster forward and 1/128 down, moved once on the frame it is made, through walls (`sub_0806D3D8`: no
  collision, read), for 25 frames, its 20 x 20 box (-10, -10) live throughout; the places of every cloud on 70 frames
  equal that closed form to the 1/65536 px. The blue souls' touch with base 10 (`+0x131C2`, read) and their wait 30
  (`sub_08042A54(2, 0x1E)`, read; Buer's 24 was measured as a hit every 25 frames, m8 48). Its picture: the cloud
  sprite's animation 0 (8 frames of 3, 3, 3, 4, 4, 3, 2, 2: three 16 x 16 cells, then a 32 x 32 cell three ways
  flipped and two more), mirrored facing left; Aria's OBJ row 3. Its sound: 0x8E every second cloud (read).

### 61.2 Built on the station

- **The freeze** (`combat.c` `attack_box` with `ON_FREEZE`, Fusion's `ProjectileIceMissileHitSprite` and
  `ProjectileIceMissileDealDamage`, read): only a sprite weak to freezing (`WEAKNESS_CAN_BE_FROZEN`) freezes. Solid for
  projectiles: frozen, not hurt, no sound. Weak to freezing and not to what the soul hurts (a Ripper): frozen, not hurt.
  Hurt by the soul: hurt and frozen, and a hit that would kill it while not frozen leaves it 1 health and frozen; a
  frozen one it would kill dies. Frozen is Fusion's own: freezeTimer 240, standingOnSprite 0, paletteRow 15 -
  (spritesetGfxSlot + frozenPaletteRowOffset), `SOUND_FREEZE_SPRITE` (0x146) if not already playing, the flash 17.
  Fusion's sprite code counts it down (one every second frame: 240 lasts 480 frames, measured), thaws it and makes it
  a platform meanwhile; the unit already stood on Fusion's frozen and solid sprites (`soma.c`, STANDING_ENEMY), and he
  does on these (VERIFIED, `stand`). A sprite immune to projectiles is left alone. What each soul hurts is its own
  rule: Cockatrice a red soul's (missiles, its Aria worth, `m8-soma-engine-r3.md` 4), Catoblepas a blue soul's (any
  weakness, 60).
- **Cockatrice** (`souls.c`, red kind 0x13 in combat.c's spear slots, so its cost, its "one at once", a ride's and a
  door's clearing are the other red souls'): its beam as 61.1, following him (his x with its fraction, his feet's whole
  pixel: the station's feet stand on quarter pixels, Aria's on whole ones). Each frame the point's box goes through
  `sc_stone_hits` (the red souls' rule with the freeze, once a throw) and breaks missile blocks in its cells, as every
  red soul's. **Reading, for the lead:** the box's points stay on the beam (Aria's two wrapped points are not
  reproduced): on level ground most points are inside the floor, so its reach there is about 30 px in front of him at
  his feet and the eye above his hand; thrown from above it reaches 224 px along the beam. Drawn from `sc_draw`: the
  eye's parts from Aria's sprite data in the image, and the eight pieces as 32 x 16 entries (the cell's two drawn
  rows) with the double-size flag at Aria's 32 x 32 entry's centre, with Aria's own matrix (OAM matrix 31 - slot):
  the same pixels (its rows 0 and 3 are blank; the box's clipping is the same height, wider by up to a pixel where the
  turned cell overhangs its 32 px). Not built: its sound.
- **Catoblepas** (`souls.c` `souls_cato_step`, from combat.c `guard_step` while it is the blue soul; struct Breath):
  the breath as 61.1, its start test `soma.c` `soma_breath_ok` (on the ground; not hurt, frozen, carried, held by
  Zazabi, on a ladder, a bat, at a ceiling, in an attack state, a slide or a back-dash; from a crouch only where he can
  stand). `soma.c` holds him while he breathes (no key taken; his stored speed still moves him that frame, then none
  is stored) and tries the start again at the end of his frame (`combat.c` `sc_cato_late`), because the station's
  souls step runs before his move and Aria's soul update after the player's: so the breath starts on the landing frame,
  as Aria's. Clouds by Aria's closed form from their making; their boxes through `sc_cloud_touch` (the blue souls'
  touch, base 10, a wait of 31 frames a sprite, the freeze); no blocks. `soma_gfx.c` plays animation 53 while he
  breathes and two frames after. A room change, a ride, the blue soul changed on his page: the breath and its clouds
  end. Drawn from `sc_draw`, the cloud sprite's frames from the image: a 16 x 16 cell in one of three places, a 32 x 32
  one as two 32 x 16 halves in one of two (a vertical flip swaps the halves); at most two of each show at once while
  he breathes (clouds 5 frames apart: the two last 32 x 32 cells are never out together, INFERRED from the frame
  lengths). **Reading:** the clouds take the souls' rows' tiles and row 2, so while a red soul thrown before the breath
  is still out they are not drawn (their boxes still act), as row 2 then holds the red soul's colours (the rule
  `sc_soul_palette` already had). Not built: its sound.
- **Placement** (`tools/soma_pickups.py` `ice_souls_to_data_room`, after Grave Keeper's step; `seeds/soma-pickups.json`
  regenerated): Sector 5 data room 1 (MARS's major location 11) gives Undine, Catoblepas and Cockatrice, in that order;
  Sector 2 room 25's canister keeps Zombie, Waiter Skeleton and Lubicant, room 50's Werewolf, Basilisk and Cagnazzo
  (three souls each now; no other row moves). `layout.json` keeps no hash of this seed (the playtest image's SHA-1 is
  printed by `make samus-mode`, 61.4). A canister's picture is its first soul's kind (`m8-soma-pickups.md` 15): both
  stay red and yellow as before (Werewolf red, Zombie yellow).

### 61.3 The check `soma-stone`

The playtest image, one session (Main Deck room 8, block 8), about 12 s: `cock`, `freeze`, `stand`, `cato`, `air`
and `place`, each judged against Aria's measured tables or Fusion's rule (`tools/README.md`; the steps in the check's
docstring). VERIFIED there: Cockatrice's beam matrix and first pieces equal Aria's on all 32 frames thrown left and
right, its eye's entries too, its tiles and colours Aria's; the Hornoad at its first point is hit on frame 7 and left
1 health, frozen; a missile block at point 2 breaks on frame 6; the frozen Hornoad hit again dies; a Ripper is frozen
and not hurt, its row the frozen one, Fusion's freezing sound started once; a missile-only Mimic tank is hurt (200 to
171) and not frozen; he falls onto a Ripper Catoblepas froze in mid-air and stands on it (his feet 1 sub-pixel from its
top, STANDING_ENEMY); held, Catoblepas breathes on every frame, MP falls on frames 3, 7, ... 39, 8 clouds in 40
frames, no key moves, turns or crouches him, the clouds' entries equal Aria's measured ones on all of frames 1-40
(cells identified by their tiles against Aria's sheet), row 2 the cloud's colours, a Hornoad in their path frozen and
hurt on frames 0 and 31; let go, the clouds are gone the next frame and animation 53 stays two frames; R from a jump
starts the breath on the landing frame, none in the air. The image's tables give the three souls at major 11 and
neither soul at the two canisters. **Not played:** the 5/5 download itself. On the bare MARS base (the playtest
image's) no door record of Sector 5 names room 5 or 6: vanilla's doors 11-13 and 80 (room 6) and 52 (room 5) read 255
in every field, and door 89 (room 5 in vanilla) sits in room 16, where doors 83 and 90 lead (VERIFIED: the records
read with `tools/fusion_doors.py`'s parser on both bases). So the check cannot load the data room through a door.
**Open, for the lead:** whether the Sector 5 data room (Undine and Mandragora's spot before this change, now these
two's as well) can be reached in play on the bare base was not looked into here (ASSUMED: MARS's per-seed patcher or
its own room changes give a way in; not checked). The giving is `pickups.c` `give_all`, every spot's.

Mutations (`SOMA_STONE_MUTATE`), each recorded failing in `build/mut-stone-<name>/`: `freeze` (STONE_MUT_NO_FREEZE: 6
problems, in cock, freeze, stand and cato), `cock` (STONE_MUT_NO_COCK: 10, cock and freeze), `cato`
(STONE_MUT_NO_CATO: 11, stand, cato and air), `flat` (STONE_MUT_BEAM_FLAT: the beam's matrix on 31 frames each way),
`cloud` (STONE_MUT_CLOUD_FLAT: the clouds on all 40 frames), `place` (the table as before, `placement(ice_souls=False)`:
both of place's tests). VERIFIED, run here.

Taken (`m3-heroes.md` 6): IWRAM 0x03006700-0x0300675B (`struct Breath`, lane O's round-3 reserve); OBJ tiles 0x90-0x95
and 0xB0-0xB5 for Cockatrice (inside the red souls' time-shared range), 0x80-0x95 and 0xA0-0xB5 for the clouds (the
souls' rows, while no red soul is out); OBJ row 2; OAM matrix 31 - slot. No patch site. Symbols: `soma_a_red_cockatrice_use`,
`soma_a_cato_sheet`, `soma_a_cato_palette`, `soma_a_cato_sprite`, `soma_a_cato_vy` (Aria's, read in the image).

### 61.4 State at the commit

- `soma-stone` PASS (about 12 s); its mutations `freeze`, `cock`, `cato`, `flat`, `cloud`, `place` each FAIL at their
  own steps (VERIFIED, run here; results in `build/mut-stone-<name>/`).
- The suite (`make test JOBS=10`): 199 unit tests OK; 249 of 250 emulator checks PASS; `soma-weapon-gfx-mars-demo`
  FAILS, 58.2's known failure (Claimh Solais's picture, crouched and standing, on 12 and 13 of 44 frames).
- `make samus-mode` SHA-1 da2ef35bb941c517932981bde26a104ef51b417a, byte for byte the image `soma-stone` passes on
  (VERIFIED); `make demo` d11760492806b819bf9c7e4459e51fa7cf5a9af9.
- Not done: the two souls' sounds (Aria's 0xCD and 0x8E); Aria's wrapped box points (a Reading, 61.2); the clouds
  while a red soul is out (not drawn, 61.2); the castle (untouched, the Reading of the decision's session). Nobody
  has played it.

## 62. Mandragora at the Wide Core-X, with Hrunting (2026-11-19)

The lead's decision in `00-lead-directives.md` (2026-11-19, "Mandragora at the Wide Core-X, with Hrunting"): Sector 5
data room 2 (MARS's `ARCData2`, major location 13), where Mandragora was placed, is never given in play: MARS's data
rooms pick their one download by the area alone, area 5 gives `ARCData`, and `ARCData2` is listed only under area 7,
which no room of play uses (VERIFIED by that entry's session, read in `ref/mars-fusion-asm/src/nonlinear/data-rooms.s`).
The placement checks gave him each spot's things by a poke, which is why it was not seen.

- **Built (data only):** `tools/soma_pickups.py` `mandragora_to_wide_core`, after the Ice Missiles' step and run on
  every placement: Mandragora leaves Sector 5 data room 2 for the Wide Core-X (Sector 3 room 25, major location 12),
  after Hrunting. The data room's row stays (the table's rows and numbers do not move) and gives nothing; `check`
  refuses any thing there ("No spot of the Soma mode may be ARCData2"). `seeds/soma-pickups.json` regenerated; the
  tables of `m8-soma-pickups.md` 2 and of 3.1 and 18 here updated in those rows. Two unit tests.
- **Measured** (`soma-boss-wide`, which absorbs the Wide Core-X as Soma; its `spot_thing` now takes a spot's several
  things): MARS's bit 0xC set; his record gains Hrunting (+0x61, 0 to 1) and Mandragora's owned nibble (+0xD2, 0x00 to
  0x10) and nothing else; the box reads "Hrunting, Mandragora" with an empty second line (`pickups.c` `message`: names
  joined while they fit a line, the kind only for one thing). VERIFIED, run here.
- Where Power Bomb blocks open for him: in MARS's (vanilla's) location order the second Sector 5 download came right
  after the Wide Core-X, so about where Samus's did (the decision's own reasoning; reachability not walked).
- Checks run for it: `soma-boss-wide`, `soma-boss-serris`, `soma-boss-megax`, `soma-stone`, `soma-pickups-playtest`,
  `soma-pickups-major`, `soma-mode`: PASS. The suite at the commit: 62.1.

### 62.1 State at the commit

- The suite (`make test JOBS=10`): 201 unit tests OK; 249 of 250 emulator checks PASS; `soma-weapon-gfx-mars-demo`
  FAILS, 58.2's known failure (the same frames as at 61.4).
- `make samus-mode` SHA-1 2b0a9ef98ac9be04d8314f115875b54262fa89d2, byte for byte the image `soma-stone` passes on
  (VERIFIED); `make demo` d11760492806b819bf9c7e4459e51fa7cf5a9af9 (unchanged: the demo carries no Soma pickups).
- Not walked: reaching the Wide Core-X as Soma by himself (the check warps there). Nobody has played it.

## 63. Built: the element hit graphics (2026-11-19)

(Sections 63 and 64 were 61 and 62 on their own branch, `refs/heads/claude/jolly-moser-e4c7cf`; renumbered at round 4's
integration, 65, beside the trunk's 61 and 62.)

The lead's note of 60 ("Rahab's sword needs its visual ice "puff" when hitting non-resistant enemies. Check this for
all elements, each has a unique graphic to go with their sound effect"), built after 60's commit on the lead's word.
`src/soma/elemfx.c` (one call from `soma.c` `swing_hit`, two from `soma_gfx.c`: the drawing and the VBlank's copy;
`combat.c` `sc_lv_free_slot`); check `soma-fixes-1119f`; spike `tools/spikes/soma-mode/elem_fx.py`.

- **Aria, measured in the castle** (`elem_fx.py`: Soma on 00-03's zombies, the hardware OAM's entries whose tiles
  equal cells of the common sheet; VERIFIED): Rahab's Sword on a zombie (weak to Slash) shows Slash's effect (60.1's
  animation 13, palette row 8), Vjaya (its attribute 0x08 is Thunder, not Dark) Thunder's (animation 16, row 6). Each
  part's cell, size, place from the effect's point, flip (the effect's random one, mirrored, and the part's own) and
  each sprite frame's duration are the sprite's data; the effect shows first on the frame of the hit's damage number.
  Aria's OBJ rows 6, 7 and 8 are the ROM's 0x08209A40, 0x08209A60 and 0x08209A80 (the 32 bytes found there). So the
  elements' bits are 0x01 Slash, 0x02 Flame, 0x04 Ice, 0x08 Thunder, 0x10 Dark, 0x20 Holy, as Aria's code orders them.
- **Built:** on each sprite his blade hurts or blocks (`swing_hit`'s landed hits) with a weapon whose element index n is
  2 or more (sound.c's rule: the weapon's elements; the station's enemies have no weaknesses yet), an effect at Aria's
  point (`sub_0806B658`: across, the middle of where the blade's box and the sprite's meet; down, the middle of the
  blade's box; inside the sprite's box), flipped by the frame counter's low bit (Aria: its random number). It is drawn
  from the hit's frame with Aria's animation n, its parts as OAM entries in front of his parts (priority one over his,
  so in front of the station's sprites as Aria's is in front of its enemy), its tiles copied from Aria's common sheet
  into columns 8-31 of the free sprite graphics slot the LEVEL UP sign uses (the sign takes 0-4) when its frame changes,
  Aria's row in that slot's palette row while it is out; at most two at once; gone when its animation ends or the room
  changes. Plain and Slash hits (n 0 and 1) have effects in Aria too and are not drawn, as their sound is not played.
  Per frame with none out: two loads in the drawing and two in the VBlank.
- **The check** (`soma-fixes-1119f`): Laevatain (flame), Rahab's Sword (ice), Vjaya (thunder), Kaladbolg (dark),
  Mystletain (holy) each swung once at a held Hornoad: on every frame of each animation the entries, their tiles in VRAM
  and the palette row are Aria's data (read from the ROM by the check, not from the unit), and the point is Aria's rule
  on the blade's box and the Hornoad's; nothing after (VERIFIED, all five; 40, 34, 25, 18 and 37 frames). The ice puff
  was looked at in the check's picture: in front of the Hornoad. Mutation `fx` (`SOMA_MUT_NO_ELEMENT_FX`): no effect,
  FAIL (VERIFIED).
- **Not done:** his souls' hits (Aria's red souls have elements too) draw nothing; the effect is not drawn while the
  LEVEL UP sign shows a different row (its colours there) or while a broken canister's pictures are out; with no free
  sprite graphics slot in the room there is none (INFERRED rare: 17 of Fusion's 130 sets reach slot 7).

### 63.1 State at the commit

- `soma-fixes-1119f` PASS (about 25 s); its mutation `fx` FAIL (VERIFIED, run here).
- The suite (`make test JOBS=10`): 197 unit tests OK, 249 of 250 emulator checks PASS; `soma-weapon-gfx-mars-demo`
  FAILS, 58.2's known failure (its fix is on its own branch, not in this one).
- `make samus-mode` SHA-1 8d0045ebceb73e7daafa52e0bb0690d8550d0665, byte for byte the image `soma-fixes-1119f` passes on
  (VERIFIED; the check run again alone after the suite). `make demo` 84e922c4dde87cf09c4d31c7d967ac497b898faf.
- Nobody has played this image.

## 64. The plain hit effect; the heavy weapon's fix merged (2026-11-19)

The lead after 63: "I do want the plain and slash effects, add that and merge the heavy weapons commit as well"
(`00-lead-directives.md`).

- **Aria's rule, read** (cvaos `sub_0806B7D8`, 0x0806B9C8-0x0806BA06): for an enemy with no weak element (and none
  resisted) n is Holy 6, else the highest of Dark 5, Thunder 4, Ice 3, Flame 2, else the scan's 1 for Slash, which is
  then made 0: a weapon with no element but Slash, or none, shows the plain effect (animation 7, row 8). Slash's own
  effect (13, row 8) comes from the other branch, for an enemy weak to Slash (the castle's zombies: 63's measurement).
- **Built:** `elemfx.c` draws an effect for every hit of his blade (n 0 too), by that rule. The station's enemies have
  no weaknesses yet, so plain hits show the plain effect and Slash's waits for them (**Reading**, in the directives).
  Sounds unchanged: only n of 2 or more plays its element's song (`sound.c`); plain hits keep the station's own.
- **The check** (`soma-fixes-1119f`): the Knife and the Broadsword (a heavy weapon) each draw the plain effect, every one
  of its 8 frames Aria's data at Aria's point (VERIFIED). Mutation `plain` (`SOMA_MUT_NO_PLAIN_FX`, element hits only):
  FAIL for those two only (VERIFIED).
- **The merge:** 68b45fc (the heavy weapon's turn and unpack as ARM code from IWRAM 0x03006840-0x03006BFF, struct Wc
  0x0300659C-0x030065AB; `m8-soma-weapons.md` 18) merged here. Conflicts in documents only (the check counts, the tools
  table, 58.2's resolution note placed after 58.2). After it `soma-weapon-gfx`, `soma-weapon-gfx-mars-demo` and
  `soma-fixes-1119f` PASS (VERIFIED); 58.2's known failure is gone.

### 64.1 State at the commit

- `soma-fixes-1119f` PASS; its mutations `fx` and `plain` FAIL (VERIFIED, run here).
- The suite (`make test JOBS=10`): 197 unit tests OK, 250 emulator checks PASS, none failed or skipped (VERIFIED).
- `make samus-mode` SHA-1 a7dfffe3dc31a328071aae8266002e86500864b8, byte for byte the image `soma-fixes-1119f` passes on (VERIFIED). `make demo` 557ecd677038a76993d2d4536bc245ec6dc51c7e.
- Nobody has played this image.

### 64.2 The menu's fixes merged

The lead: "Yes, merge it" (99541a5, his menu after the lead's play: lists before A, recently used first, sprites kept
after it, blue souls numbered as Aria's; `m9-soma-menu.md` 6), merged here without conflicts; nothing of
`m1/crossing-prototype` after it (its Ice Missiles work) is in this merge. After it: 197 unit tests OK, 250 emulator checks
PASS, none failed or skipped (VERIFIED, `make test JOBS=10`). `make samus-mode` SHA-1
1e8ca52f5221946979db14148555a9c6ff17102e, `make demo` 8eac4482b4b391732bad5b6698bfdf3945458c79. Nobody has played this image.

## 65. Integration of round 4 (2026-11-19)

Round 4 (`m8-orchestration.md` 12; the lead's order in `00-lead-directives.md`, 2026-11-19, "Soma's round 4 with
parallel lanes") runs every lane in its own worktree, branched from `m1/crossing-prototype` at 2a4a866 (10d44e6 with
the Doppelganger's entry). The integration merges in its own worktree, branch `claude/r4-integration-d11520`, cut
from 10d44e6, with `git merge --no-ff`; it does not merge into `m1/crossing-prototype` and does not push (the lead
merges the branch). Shared documents (this one, `m3-heroes.md`, `CLAUDE.md`, `tools/README.md`, `docs/README.md`) are
the integration's; lanes list what to add.

| Branch, at | Merge | What |
|---|---|---|
| `claude/jolly-moser-e4c7cf` 508cd9e | e15c0e2 | the playtest fixes after e9fc955: the element hit graphics (63), the plain hit effect and the heavy weapon's turn from IWRAM (64; 68b45fc of `claude/angry-pike-7ae57d`, `m8-soma-weapons.md` 18), the menu's merge (64.2) |
| `claude/r4-engine-24bb03` 8df3790 (lane E) | 65.4 | the engine pieces (66, `m8-soma-engine-r4.md`): the Slime's end, the spear's re-hits, no damage numbers, his speed through a door, the Hippogryph's blocks, the Panther's flicker, water, his per-frame cost in the Novas' room, attacks from ladders and ledges, the climbing look |
| `claude/r4-bosses-6f5d2e` 68be6bb (lane B) | 65.5 | Yakuza and Nettori as Soma, a Core-X's X at his weapon, a heavy weapon before Mega-X (`m8-soma-bosses.md` 9; `tools/soma_logic.py`) |
| `claude/r4-souls-red-996d16` a05e693 (lane O) | 65.6 | the other red souls (Axe Armor, Skull Archer, Killer Fish, Blue Crow, the thrower's five variants, Siren, Durga; `m8-soma-souls.md` 7), Bomber Armor's Power Bomb blocks and the wave-gate rule as the lead last gave it (7.4, 7.10) |
| `claude/r4-souls-other-8753e4` ee9c1e5 (lane O2) | 65.7 | blue, yellow and ability souls: Iron Golem, Zombie Officer, Shadow Knight, the dive kick and its rebound, Arc Demon, Giant Worm, Wooden Golem, Basilisk, Lubicant, Headhunter (`m8-soma-souls.md` 8-13) |
| `claude/compassionate-satoshi-bde9c2` b1a59f6 (lane P) | 65.8 | pickups and logic: every other canister, a revealed tank's own picture, the Kagos and petrification, the pickup box (Aria's descriptions, Galamoth's text), the canister drawn whole, the "speed block from below" gate (`m8-soma-pickups.md` 19-27) |
| `claude/stoic-jackson-82f555` 5b0a6f7 (lane M) | 65.9 | his menu: item icons in EQUIP and ITEM USE, no white flash, Aria's status word; the old black-and-white page removed (`m9-soma-menu.md` 7, 8) |
| `claude/inspiring-euler-b9d531` 7bc3ec8 (lane D) | 65.10 | the Doppelganger: Soma's sets A and B in the castle and on the station, SELECT swaps, UP+SELECT the map (`m10-doppelganger.md`; the lead's cfb6c87 comes with it) |
| `claude/r4-bosses-6f5d2e` 1bb3a32 (lane B, again) | 65.12 | Yakuza's grab holds him and Samus's wiggle frees him; Mega-X keeps both rules (the lead's d14ef30; `m8-soma-bosses.md` 9.10) |

### 65.1 The fixes branch

- **The heavy weapon's commit comes with it.** The fixes branch had merged 68b45fc (the tip of
  `claude/angry-pike-7ae57d`; nothing of that branch is beyond it, VERIFIED `git log`) at 9fa6361, on the lead's word
  "merge the heavy weapons commit as well" (`00-lead-directives.md`, "the plain and Slash hit effects; the heavy
  weapon's fix merged", about 14:44). The integration's brief said to leave `angry-pike` unmerged after the lead's
  "Play as is", which was said earlier that afternoon (about 14:00, in another session; INFERRED from that session's
  last activity); the later word is followed. **Confirmed by the lead**, asked at the integration whether 68b45fc
  stays in the integration branch: "Keep it".
- **Section numbers.** Both sides had added a 61 and a 62. The trunk keeps its 61 (the Ice Missiles) and 62
  (Mandragora at the Wide Core-X); the fixes branch's 61 and 62 are 63 and 64 here, and every reference to them was
  changed (`elemfx.c`, `soma.c`, `soma_gfx.c`, `combat.c`, `symbols.txt`, `soma_fixes_1119f.py`, `tools/README.md`,
  `m3-heroes.md`, the directives).
- **Conflicts** (each read after the merge): `CLAUDE.md` and `tools/README.md`'s counts; `tools/README.md`'s check
  rows (`soma-stone` and `soma-fixes-1119f` both kept); the directives (the fixes branch's entry placed by time, after
  the Ice Missiles' entry and before Mandragora's move); `m3-heroes.md` 6 (below); `symbols.txt` (both blocks kept);
  this document (above). Code merged without conflict.
- **Where they meet** (VERIFIED, `m3-heroes.md` 6 and the addresses in `src/soma/` compared): IWRAM struct Efx
  0x030066C8-0x030066E5 (63) and struct Breath 0x03006700-0x0300675B (61), with lane B's old reserve
  0x030066E6-0x030066FF and lane O's 0x0300675C-0x0300677F between and after them unused; the unit's IWRAM code
  0x03006840-0x03006BFF and struct Wc 0x0300659C-0x030065AB (64). OBJ tiles: Cockatrice's and Catoblepas's in
  0x80-0x95 and 0xA0-0xB5 (row 2); the element effects in columns 8-31 of the LEVEL UP sign's slot (slot 7's
  0x3C8-0x3DF and 0x3E8-0x3FF in most rooms) and that slot's row. Nothing is claimed twice.
- **The lead's "Add the elemental hit graphics" (60.1):** built for his blade's hits by 63 and 64 (Flame, Ice,
  Thunder, Dark, Holy and the plain effect; `soma-fixes-1119f` with mutations `fx` and `plain`). **Open:** his souls'
  hits (Aria's red souls have elements) draw none; Slash's own effect waits for the station's enemies to have
  weaknesses (the lead: "We will discuss enemy resistances later").

### 65.2 The per-frame budget on MARS

Measured with `tools/spikes/soma-weapon-timing/timing.py mars-demo` (its default runs: Claimh Solais standing, the
Short Sword, the Hammer, Claimh Solais crouched; 32 frames from the press) on the merged code (VERIFIED, run here):

- `SW_PROF`: the heaviest swing frame (the frame after the press, standing) enters the heavy draw at line 169 and
  leaves it at 192 (scanlines from the V-blank's start); crouched 157 to 180. The fixes branch's tip (508cd9e) and
  68b45fc alone give the same lines (192 and 191): the trunk's work since 99541a5 (the Ice Missiles, Mandragora's
  move) adds nothing measurable to a swing frame.
- `SW_BURN` (about 100 turns to a scanline, on every heavy frame): 500 and 1000 no lag; 1500 a lag (14 station frames
  off Aria's); 2000 30 frames off, on the merge, on 508cd9e and on 68b45fc alike.
- **So the margin is about 10 to 15 scanlines** (12,000 to 18,000 cycles) on the MARS demo base's heaviest swing
  frame, not the 20 that `m8-soma-weapons.md` 18.4 recorded; the same on 68b45fc, so it was never 20 in these runs
  (INFERRED: how 18.4's +20 was run is not written; its note there). Per-frame work that lanes add to his swing
  frames eats it; `soma-weapon-gfx-mars-demo` reports the station a frame behind when it runs out.

### 65.3 State at the merge

- The suite (`make test JOBS=10`): 201 unit tests OK; 251 emulator checks PASS, none failed or skipped (VERIFIED).
  `soma-weapon-gfx-mars-demo` passes: 58.2's known failure is gone on this line too (the trunk's 61.4 and 62.1
  recorded it failing). The run took about 12 minutes, with four other lanes' emulators on the laptop at once.
- `make samus-mode` SHA-1 749f829fe2509d00aee40dec576a7a5b35ec6fe7, byte for byte the image `soma-fixes-1119f`,
  `soma-stone`, `soma-menu` and `soma-fixes-1119e` pass on (VERIFIED). `make demo`
  f56acdf2dcbf22274470d1f293830cd9df7ba6c3.
- Nobody has played this image.

### 65.4 Lane E, the engine

- **Merged** `refs/heads/claude/r4-engine-24bb03` at 8df3790 (11 commits on 10d44e6). Conflicts: `symbols.txt` (both
  blocks kept: the element graphics' two symbols, then lane E's two Fusion tables) and this document (lane E's
  unnumbered section is 66). `soma.c`, `combat.c` and `soma_gfx.c` merged without conflict. Lane E claims no RAM in
  shipped images (`SOMA_PROF` writes 0x030067F0-0x030067FF in test images only), so nothing new meets 65.1's map.
- **Left as lane E left it:** `SOMA_DMA_TILES` (his tiles by DMA, 66 and `m8-soma-engine-r4.md` 8.5) stays off, for
  the lead: on, the Knife's swings near the Novas lag far less, but `soma-boss-charge` and `soma-x-red`'s bots, tuned
  to the old lag, fail until re-tuned.
- **The MARS budget** (65.2's runs again, VERIFIED here): `SW_PROF`'s heaviest frame leaves the heavy draw at line 189,
  3 lines sooner than at 65.2 (crouched 178); `SW_BURN` 1500 still lags (14 frames off, as before), 2000 19 frames
  off, 2500 23. The swing frame's margin stays about 10-15 scanlines: lane E's savings are in his update's probes,
  which the spike's quiet room barely uses.
- **The Novas' room** (Sector 3 room 17, lane E's spike `nova_lag.py` with its run of 14 swings, `PLAYTEST=1
  BASE=mars`; VERIFIED here): Claimh Solais lags **52 of 308** swing frames with both repairs (71 with lane E's
  alone, 82 with the IWRAM turn alone, `m8-soma-engine-r4.md` 8.1); with `SOMA_PROF` 64; the Knife 15 of 308
  (24 on lane E's branch). His update's mean there 8.3 lines standing, 9.2 walking. **Open:** a heavy weapon still
  lags a sixth of its swing frames in that room (the picture's drawing, up to 32 lines a frame there).
- The suite (`make test JOBS=10`): 201 unit tests OK; **255 emulator checks PASS** (251 + `soma-vdoor`, `soma-cost`,
  each also `-mars-demo`), none failed or skipped (VERIFIED). About 13 minutes with the laptop loaded (load about 20).
- `make samus-mode` SHA-1 9b84df975965ceaa0bc35dc8c90738112723d21d, byte for byte the image `soma-menu`,
  `soma-fixes-1119f` and `soma-stone` pass on (VERIFIED); `make demo` b5945ecaa52a66839f6a83fc82e4b60d6076fe8e (his
  code changed; the demo has the hero units).

### 65.5 Lane B, the bosses

- **Merged** `refs/heads/claude/r4-bosses-6f5d2e` at 68be6bb (one commit on 10d44e6). Conflict: `m3-heroes.md` 6 only
  (lane B's `struct Fx` +0xA beside 63's `struct Efx` rows; both kept). Lane B's paragraph in this document's 7, its
  rows in `tools/README.md` and `soma.c`'s one `#ifndef` merged without conflict.
- **Where lanes met: three of lane B's checks failed on the merge** and passed on lane B's own branch (VERIFIED,
  each run there and on scratch merges):
  - `soma-boss-yakuza` and `soma-boss-nettori` read the stun timer 15 the frame after a hit where they wanted 16.
    The same hits, 15 each, land two frames sooner (Yakuza 1,853 against 1,855 on lane B's branch, Nettori 1,179
    against 1,181): the Broadsword's swings no longer lag there, with either the heavy weapon's turn from IWRAM (63's
    branch) or lane E's savings merged onto lane B (both scratch merges fail the same way). Fusion's 17 for a hit of more
    than 3 is read 16 when a lag frame falls between his hit and the read, 15 when none does (INFERRED: his hit is
    made in his update, before the sprites' own). **Changed:** the checks take 15 or 16 (`soma_boss.py` `STUN17`);
    a hit of 3 or less (9) reads 8 or 7 and still fails (mutation `r4`: FAIL, timer 8, VERIFIED).
  - `soma-boss-charge` (only with lane E): the eye dies sooner (451 frames against 554) and the bot ends in the dip at
    the statue's foot, which `to_x` cannot walk out of, so the jump under the resting core never came. **Changed:**
    `to_x` hops when the walk has not moved him for 6 frames (`hop=True`, this step only). Mutation `corex`: FAIL
    (VERIFIED).
  Re-run after the change: all three PASS (VERIFIED).
- **The Samus Eater pits still hold him** with lane E's door repair in (lane B's probe `n5` re-run here, `r4.py n5i`:
  x pinned at 545-547, his jumps never above y 1,339, HP falling; VERIFIED). Lane E's repair keeps his speed only at
  a door's room change; the re-seed that zeroes it every frame a Samus Eater moves Fusion's x is untouched. **Open**
  (lane E's, `m8-soma-bosses.md` 9.4).
- The suite (`make test JOBS=10`) before the change: 211 unit tests OK (201 + `test_soma_logic.py`'s 10); 254 of 257
  emulator checks PASS, the three above FAIL; after the change those three PASS (re-run alone, VERIFIED); the next
  merge's suite runs them all again.
- `make samus-mode` SHA-1 04e0c85eb6dcd0c79be7a38e0b7803d10ce27614, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 9f73c1ad0870c8e03ee1a0c2b921278531a0fadd.

### 65.6 Lane O, the red souls

- **Merged** `claude/r4-souls-red-996d16` at **a05e693**, two commits beyond the 8550181 named to the integration:
  d7e3993 (Bomber Armor's blast breaks the screen's Power Bomb blocks) and a05e693 (the wave-gate rule replaced: any
  soul meets a gate's switch from either side, no weapon through the gate; his logical Wave Beam the lead's twelve),
  both built on the lead's answers committed to `m1/crossing-prototype` after this branch's base (d14ef30, b380b82;
  their directive entries came with the trunk's merge, 65.11). A first merge at d7e3993 was
  abandoned when a05e693 landed. Conflict: `symbols.txt` (both blocks kept). Lane O's own rows in section 4 (the Power
  Bomb and wave-gate gates), `m3-heroes.md` 6's bullet and `tools/README.md`'s rows merged without conflict.
- **Where lanes met:** `soma-wave` (and `-mars-demo`) part S proved the spear met the switch by its slot's bit in
  the spear's hit mask; lane E's E15 moved the spear to the red souls' per-slot wait (`RW`, no mask), so the bit
  stayed 0 though the switch opened. **Changed:** S takes the mask's bit or the wait's hit count (`combat.c` RW +0x19,
  0x030067E1). Mutations `behind` and `old` still FAIL (VERIFIED).
- **`soma-boss-charge` is fragile:** on the merge at d7e3993 its bot reached the eye twice in 3,000 frames (the eye
  outlived the fight); at a05e693 it passes. Its kite bot is tuned to frame timing (lane E's note, `m8-soma-engine-r4.md`
  8.5); small changes of cost move it.
- RAM: `reds.c` takes none; lane O's reserve 0x03006600-0x0300663F and 0x0300675C-0x0300677F stay unused (VERIFIED,
  `reds.c` read). OBJ: the red souls' time-shared tiles 0x80-0x9C and 0xA0-0xBC, row 2; OAM matrices 26-31 (the
  spear's) while the Axe Armor is equipped. Nothing claimed twice.
- The suite (`make test JOBS=10`): **218 unit tests OK** (211 + `test_soma_gates.py`'s 7); **263 emulator checks
  PASS** (257 + `soma-reds`, `soma-wave`, `soma-reds-thrower`, each also `-mars-demo`), none failed (VERIFIED).
- `make samus-mode` SHA-1 9739ebaf96ae77a4aa7e1b75a90d27e1852a1ca0, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 810152b88b461efc1cb34ce799cfb2940ebefaa7.

### 65.7 Lane O2, the other souls

- **Merged** `refs/heads/claude/r4-souls-other-8753e4` at ee9c1e5 (8 commits on 10d44e6). Conflicts: `combat.c` (63's
  `sc_lv_free_slot` and lane O2's `sc_free_gfx_slot`, the same answer: both kept), `symbols.txt` (both blocks),
  `m3-heroes.md` 6 (`struct Ws` and `struct Wc` as on this branch, then lane O2's `struct O2` row; lane O's
  0x03006600-0x0300663F marked unused, `reds.c` taking none) and `m8-soma-souls.md` (lane O's 7, then lane O2's 8-13:
  no number twice). Lane O2's two directive entries (the dive kick after a double jump; the rebound) merged at the
  end of the directives.
- **Where lanes met: Shadow Knight and the element hit graphics take the same slot.** Both use the room's highest free
  sprite graphics slot (`lv_free_slot`) and its palette row: the knight all 64 tiles, the effects columns 8-31 of it.
  The knight stood aside for the LEVEL UP sign and a broken canister; the effects for a broken canister only, so a
  hit while the knight is out would write over its tiles and colours (INFERRED from the code; not seen). **Changed:**
  `elemfx.c` stands aside while the knight is out (no effect begins, those out end), as for a broken canister. Under
  test: `soma-souls-sk` (`-mars-demo`) step X, a Hornoad held at his chest (the room's Zebesian takes nothing from a
  swing): his blade hurts it (1 beside the knight's hits) and no effect is made, the knight's row keeps its colours;
  mutation `over` (`SOMA_MUT_FX_OVER_KNIGHT`): FAIL, one effect made (VERIFIED). **A Reading for the lead:** while the
  knight is out his hits show no hit graphic.
- RAM: `struct O2` 0x030065C0-0x030065FF (lane O's round-2 reserve, first half). OBJ: the knight's slot (above); OAM
  matrix 25 (the Giant Ghost's: one blue soul at a time) while it grows. Nothing else claimed twice (VERIFIED, rows
  against the code's addresses).
- **The MARS budget** (65.2's runs, VERIFIED here): the heaviest frame still leaves the heavy draw at line 189;
  `SW_BURN` 1000 no lag, 1500 14 frames off, as at 65.4: lane O2's per-frame work costs his swing frames nothing
  measurable. Lane O2's warning (an air swing's first frame on a base without the IWRAM turn) does not apply here:
  `soma-swing` (`-mars-demo`) pass.
- The suite (`make test JOBS=10`): 218 unit tests OK; **271 emulator checks PASS** (263 + `soma-souls-flags`,
  `soma-souls-sk`, `soma-souls-dk`, `soma-souls-yellow`, each also `-mars-demo`), none failed (VERIFIED).
- `make samus-mode` SHA-1 4e76b3bde96818f12b3bbb05562f9ae7cc4e697e, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 1c3b1cccb43bb1889b896a6bc8c7f7bbee848a6a.

### 65.8 Lane P, pickups and logic

- **Merged** `refs/heads/claude/compassionate-satoshi-bde9c2` at b1a59f6 (8 commits on 10d44e6). Conflicts:
  `m3-heroes.md` 6 (lane P's canister slots, its canister drawn whole and its box text, around lane O2's Shadow Knight
  bullet: all kept) and `port-hero-gates.md` (lane O's `wave_gate` and lane P's `speed_block_below` rows: both kept).
  `amenu.c` (lane P's one line in `str()`), `soma_boss.py` (lane P's reading of the box for lane B's older checks) and
  `make_facts.py` (lanes O and P) merged without conflict.
- **Where lanes met:** `soma-boss-megax`'s step `place` (lane B, written before lane P's box) wanted the box's old
  second line, the kind word "Weapon"; lane P's box shows Aria's description ("Broadsword", "Wide-bladed sword.").
  **Changed:** the step compares with lane P's model of the first page (`soma_pickups.box_model`), as the bosses'
  own boxes already do. PASS; mutation `place` FAIL (VERIFIED). Lane B's `soma-boss-yakuza` and `-nettori` read their
  boxes through lane P's changed helpers and pass.
- **Open, for the lead: the one-slot rooms.** Lane P's canister drawn whole takes the lowest free sprite graphics
  slot (eight tiles, columns 0-3 of its two rows, and colours of its row); the LEVEL UP sign, Shadow Knight and the
  element hit graphics take the highest. Where the room's set leaves one slot (Main Deck room 35: slot 1; Sector 3
  room 19: slot 7) a standing canister shares it: the sign's tiles (columns 0-4) and row, the knight's whole slot and
  row, and the effects' row would meet the canister's (INFERRED from the code; not run together, lane P's note). Which
  one stands aside there is a choice (the canister for the moment, or the others while it stands); not changed here.
- RAM: `struct Cn` IWRAM 0x03006500-0x0300651F (lane P's round-2 reserve) and the box's text in EWRAM
  0x0201AE80-0x0201AF7F (inside lane P's `struct Cb` area): nothing claimed twice (VERIFIED, `m3-heroes.md` 6 and the
  code). Lane P's `fusion-mars-reveal-slot` (`src/fusion/tank_index.c`) changes every MARS image; every MARS check passes.
- The suite (`make test JOBS=10`): **222 unit tests OK** (218 + four in `test_soma_pickups.py`); 275 of **276 emulator
  checks** PASS (271 + `soma-canisters-a`, `-b`, `soma-pickup-reveal`, `soma-kago`, `soma-pickup-box`), `soma-boss-megax`
  failed as above; after the change it passes (re-run alone, VERIFIED); the next merge's suite runs it again.
- `make samus-mode` SHA-1 549e275bfe725f88433508711c6a6b1cae901841, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 499f4c289c73f3dfcbd28cecd4d81b82bee5baa7.

### 65.9 Lane M, his menu

- **Merged** `refs/heads/claude/stoic-jackson-82f555` at 5b0a6f7 (4ddb7cb and 5b0a6f7 on 10d44e6). Conflict: the
  directives only (lane M's entry on the old page, 17:30, placed before lane O2's two dive-kick entries, 18:44 and
  18:49, by time). `amenu.c` merged without conflict beside lane P's line in `str()`. Lane M takes no new RAM and no
  patch site; while the menu is up, OBJ tiles 0x1C0-0x1C7 and 0x1E0-0x1E7 and OBJ row 6 (the room gets them back);
  the old page's patch `soma-status-page` and `menu.c` now only build with `SOMA_MUT_OLD_PAGE`.
- Where lanes meet: lane M's new `soma-menu` step `mars page` presses SELECT, then R; lane D (next) makes SELECT swap
  his sets on the station and UP+SELECT open the map, so that step changes with lane D's merge (65.10).
- The suite (`make test JOBS=10`): 222 unit tests OK; **276 emulator checks PASS**, none failed (VERIFIED); no check
  added (`soma-menu` and `soma-mode` changed).
- `make samus-mode` SHA-1 03b9bc7c0581b2a91e126e3d41714288eb72f771, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 7d174b571664fb6d2b855faabec357b174aa614b.

### 65.10 Lane D, the Doppelganger

- **Merged** `refs/heads/claude/inspiring-euler-b9d531` at 7bc3ec8 (f8a6157, 9fa6e85, 7bc3ec8 on the lead's cfb6c87,
  which comes with it). 7bc3ec8 moved `struct Dg` from IWRAM 0x03006A00, inside the heavy weapon's IWRAM code
  (0x03006840-0x03006BFF), to 0x03006798-0x030067A7 (lane W's round-3 reserve, unused here: VERIFIED, `m3-heroes.md` 6
  and the code). Aria EWRAM 0x0203F2F0-0x0203F2FF (below the Samus unit's sound block) and Soma's kernel record's
  status area (no chip row) are claimed by nobody else. Patch sites Aria 0x0800C1E8, 0x085254C0, 0x085254DC: the
  build's overlap test passes.
- Conflicts: `docs/README.md` (lane D's note on the m9 row added to lane M's row; the m10 row), the directives (lane
  D's confirmation of the Doppelganger entry, then lanes M's and O2's entries), `m3-heroes.md` 6 (lane O's bullet and
  lane D's two: kept), `tools/README.md` (lane M's `soma-menu` row with lane D's UP+SELECT; the doppel row),
  `samus_mode.py` (lane D's UP+SELECT in the old page's probe, which lane M had removed: lane M's side) and
  `soma_menu.py`'s description (both).
- **Where lanes met: SELECT.** SELECT now swaps his sets on the station; UP+SELECT opens the map. `soma-menu`'s
  `settle` presses UP+SELECT (lane D) and lane M's `mars page` step presses R on that map, so it needed no change of
  its own; `samus_mode.py` no longer opens the map. No other check presses SELECT in play (the rest press it at power-on
  or in Aria's soft reset; VERIFIED by search).
- The suite (`make test JOBS=10`): 222 unit tests OK; **280 emulator checks PASS** (276 + `doppel-castle`,
  `doppel-station`, each also `-mars-demo`), none failed (VERIFIED).
- `make samus-mode` SHA-1 8867fe36af459d76439f2c82753aacec93ce1f05, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 99002414e2ae4c3dcc099f8b2b475c6da14d01f7.

### 65.11 State at the end of round 4's integration

- **All seven lanes merged** (the table above). 222 unit tests, 280 emulator checks, all PASS at 65.10 (VERIFIED).
  58.2's known failure (`soma-weapon-gfx-mars-demo`) has passed on this branch since 65.3.
- **The MARS budget at the end** (65.2's runs, VERIFIED): the heaviest swing frame leaves the heavy draw at line 189
  (192 at 65.2; lane E's savings); `SW_BURN` 1000 no lag, 1500 14 frames off: **a margin of about 10 to 15
  scanlines**, the same as at 65.2. In the Novas' room (lane E's spike, 14 swings of Claimh Solais, MARS playtest
  image) **58 of 308** swing frames lag (52 at 65.4: the lanes' later per-frame work costs a few there; 82 before lane
  E's savings).
- **Open** (none of them changed here):
  - the Samus Eater pits still hold him (lane E's re-seed zeroes his speed each frame Fusion moves Samus; 65.5);
  - the one-slot rooms: a standing canister shares its slot with the LEVEL UP sign, Shadow Knight and the hit
    effects in Main Deck room 35 and Sector 3 room 19 (65.8; which stands aside is the lead's choice);
  - a heavy weapon still lags a sixth to a fifth of its swing frames near the Novas; `SOMA_DMA_TILES` stays off (65.4);
  - while Shadow Knight is out his hits show no hit graphic (65.7; a Reading);
  - his souls' element hits draw nothing; Slash's own effect waits for the enemies' weaknesses (65.1);
  - (Yakuza's grab, "Hold, wiggle free": built by lane B since, 65.12.)
- **`m1/crossing-prototype` merged in** at b380b82 (its d14ef30 and b380b82 are directive entries only, which lane O's
  commits build on; placed after lanes M's and O2's entries, by time), so the lead's merge of this branch meets no
  conflict (a trial merge the other way met one, in the directives only; VERIFIED).
- Nobody has played this image.

### 65.12 Lane B again: Yakuza's grab; the canister's size answered

- **Merged** lane B's newer head, 1bb3a32 (one commit after 68be6bb, on the lead's d14ef30): Yakuza's grab holds him
  and LEFT and RIGHT in turn free him, Samus's numbers; Mega-X keeps both rules (nothing to change). Conflicts:
  `soma_boss.py`'s description (lane B's), `tools/README.md`'s row (lane B's, with 65.5's note on 15) and
  `m3-heroes.md` 6 (below). Lane B had taken 65.5's 15-or-16 rule on its branch: the second `STUN17` was removed.
- **Where lanes met: RAM.** Lane B put `struct Yg` (8 bytes) at 0x030066C8, free on its branch, which here is
  `struct Efx`, the element hit graphics (63; 0x030066C8-0x030066E5). **Moved** to 0x030066E8-0x030066EF, the rest of
  lane B's own reserve (`soma.c`, `soma_boss.py`, `m8-soma-bosses.md`, `m3-heroes.md` 6; 0x030066E6-0x030066E7 and
  0x030066F0-0x030066FF stay unused). VERIFIED: `soma-boss-yakuza` reads two grabs, one wiggle free and one slam
  there; its mutation `grab` FAILS; `soma-fixes-1119f` (the effects) PASS.
- **The canister's size** (lane P's question, `m8-soma-pickups.md` 27): answered by the lead, "Keep it whole"
  (d14ef30); marked there, nothing to change.
- The suite (`make test JOBS=10`): 222 unit tests OK; **280 emulator checks PASS** (no check added: `soma-boss-yakuza`
  gained step `grab`), none failed (VERIFIED).
- `make samus-mode` SHA-1 a854bd7b6e60c00722a52fd1c592ef70f6902e44, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 0c45ac0da21f1e0e33e4d82e457bbb01d0e6c373.

## 66. Round 4, lane E: the engine pieces (2026-11-19)

(Unnumbered on its branch, `refs/heads/claude/r4-engine-24bb03`; numbered at round 4's integration, 65.)

Lane E of round 4 (`m8-orchestration.md` 12; the lead's notes of 2026-11-19), written up in `m8-soma-engine-r4.md`.
Branch `claude/r4-engine-24bb03`. One row a piece, as it lands:

| Piece | State | What and where |
|---|---|---|
| E14: the Slime's end 64 px off the screen | **Built, checked** | Aria's rule read (cvaos `sub_0806D128(e, 6)`, 64 px each way) and measured; the station by Fusion's camera. `m8-soma-engine-r4.md` 1, `soma-slimehits` part E (`-mars-demo`), mutation `edge` |
| E15: the spear's and Mandragora's re-hit waits | **Spear built, checked; Mandragora as Aria's already** | Measured in Aria: the spear hits a held zombie every 21 frames, in flight and stuck in the ground; Mandragora once a throw (its box lives only while it screams, its wait 61). The spear now waits per sprite slot and hurts while stuck. `m8-soma-engine-r4.md` 2, `soma-slimehits` part P, mutation `spear` |
| No damage numbers on the station (section 46) | **Built, checked** | The numbers are compiled out (kept behind the mutation define); Aria's own in the castle stay (a Reading). `m8-soma-engine-r4.md` 3, `soma-faults` part N, mutation `num` |
| His position reset at vertical room changes | **Built, checked** | Fusion keeps Samus's speed through a door and centres her on a vertical one (read, measured); his re-seed zeroed his speed, so a jump up through a vertical door arrived at rest and Fusion sent him back down. His speed and rise now go on through a door. `m8-soma-engine-r4.md` 4, `soma-vdoor` (`-mars-demo`), mutation `reset` |
| The Hippogryph breaks shinespark blocks struck from below | **Built, checked** | The rise puts Fusion's speed booster action on the cells its head meets, before the ceiling test: Speed Booster blocks break and it rises on through (Black Panther keeps the horizontal ones; the logic is lane P's). `m8-soma-engine-r4.md` 5, `soma-hippo` part S (`-mars-demo`), mutation `blocks` |
| Black Panther flickers as in Aria | **Built, checked** | Aria's flicker is its dash animation (3) looping: a dark blue figure of him every other frame or two, his run in white streaks between (measured). The station played 3 once and held its last frame; it loops now. `m8-soma-engine-r4.md` 6, `soma-panther` part F (`-mars-demo`), mutation `once` |
| The water slowdown | **Built, checked; a Reading** | His probes report water in a real station water room (Sector 4 room 23) and he walked 1.5 px a frame there: Aria's Skula rule (32) slowed only his sinking. **Reading:** in a liquid without Skula he now moves across at half speed, as Fusion's water halves Samus's; the sinking stays Aria's. `m8-soma-engine-r4.md` 7, `soma-water` (`-mars-demo`, now also the real room), mutation `fast` |
| The lag in the Novas' room (Sector 3 room 17) | **Measured; partly repaired, checked; one repair ready but off** | Samus never lags there; his update took twice her steps' time (10.9 lines standing, 13.1 walking) and his picture's tile copy about 8 more on a frame it changed, so the heavy room tipped over (Knife swings 22 lag frames in 308, walking 6 in 150). Fusion's tables read for air, solid and dry cells, his data copied by word: 8.1 and 9.2 lines, no lag walking. **His tiles by DMA** (`SOMA_DMA_TILES`) take the Knife's swings to 1 lag frame in 308, but two bot checks tuned to the old lag (`soma-boss-charge`, `soma-x-red`) then fail: left off, for the integration or the lead. **A heavy weapon still lags a quarter of its swing frames** (its picture's turn: lane W's). `m8-soma-engine-r4.md` 8, `soma-cost` (`-mars-demo`), mutation `slow` |
| Attacking from ladders and ledges | **Built, checked** | B (or UP+B) on a wall ladder, a ceiling ladder or a ledge: his air swing (or throw) where he holds on, turned away from the wall on a wall ladder as Samus turns to shoot (read), on a ledge too (**a Reading**: Samus has no shot there), in his facing on a ceiling ladder; he holds still while it runs and turns back to the wall after. `m8-soma-engine-r4.md` 9, `soma-ladder` part B (`-mars-demo`), `soma-ledge` step attack, mutation `noattack` |
| He looks like he's climbing on ladders | **Built, checked; a Reading for the lead's eye** | His two ladder frames (131, 143) were one pose. Wall: 131 (reach, arm up) and 133 (grip, arm out at his chest) by turns every 4 moving frames; ceiling: 131 lifted 2 px on every other 4 (the pull). `m8-soma-engine-r4.md` 10, `soma-ladder` part K, mutation `look` |
| The LEVEL UP sign (section 50) | **Already built (round 3), verified in the playtest build** | Built in round 3 (`m8-soma-engine-r3.md` 8: the word, its sparkles and the second's stop, as Aria's); section 50's title still said "not built yet" and now does not. `soma-levelup`, run here on the playtest build (MARS base, the Samus mode, both modes' pickups) besides its own images: PASS. `m8-soma-engine-r4.md` 11 |

## 67. Integration of round 5 (2026-11-20)

Round 5 (`m8-orchestration.md` 13; the lead's order to finish it overnight, `00-lead-directives.md` 4686185) ran its
lanes in their own worktrees from `m1/crossing-prototype` at a5016ec (R, S, O, O2, B) or 2e543ba (E, P). The
integration merges in its own worktree, branch `claude/eager-lichterman-fc5181`, cut from 2e543ba and brought to
4686185 (the lead's directives only) by a fast-forward before the first merge, with `git merge --no-ff`, in the order
the coordinating session gave; it does not merge into `m1/crossing-prototype` and does not push. Shared documents (this
one, `m3-heroes.md` 6, `CLAUDE.md`, `tools/README.md`, `docs/README.md`) are the integration's.

| Branch, at | Merge | What |
|---|---|---|
| `claude/r5-elements-383004` a6d23d8 (lane R) | bfe4789 | the station's enemies' elements: Aria's weak and resist on the lead's table for every hit of his (`m11-soma-elements.md`) |
| `claude/r5-bosses-4df821` 23d777e (lane B) | b15c2d6 | Nightmare, Ridley, B.O.X. 2 and the Omega Metroid (MARS's rule) as Soma (`m8-soma-bosses.md` 10) |
| `claude/r5-engine-ac1797` c5b3af3 (lane E) | 091e091 | the Samus Eater pits, his tiles by DMA, the bots re-tuned, red souls at a door and at their limit (68, `m8-soma-engine-r5.md`) |
| `claude/r5-souls-red-3f0d7b` ffe0269 (lane O) | a914d33 | thirteen red souls, the songs of rounds 3 and 4's, `reds_owner` (`m8-soma-souls.md` 14) |
| `claude/r5-sax-soma-ae3a1b` ee97e47 (lane S) | 045f6a0 | a Soma in the SA-X's place (`m12-sax-soma.md`); switched to lane O's owner record at the merge (67.2) |
| `claude/r5-souls-other-8f4d1f` 55f0813 (lane O2) | 898d3aa | the dive kick's beam blocks (`m8-soma-souls.md` 10.1), the flag yellows, Peeping Eye, Great Armor, Alura Une, Final Guard, Medusa Head (15-19) |
| `lane-p-r5` 04ce25c (lane P) | b2160ae | the LEVEL UP sign stands aside, the logic room to room, the walker on, the dive kick in the logic (`m8-soma-pickups.md` 28-31); `WAVE_BUILT` brought up to date (67.3) |

RAM: each lane took new IWRAM only from its range in the coordinating session's note (`r5-ram.md` in the shared notes:
0x03006C00-0x03006E3F, above the unit's IWRAM code). Checked at each merge against the code's addresses (VERIFIED,
`git diff` of each branch's `src/` for 0x02/0x03 addresses): R `struct El` 0x03006D40-0x03006D5F; B `struct Om`
0x03006D60-0x03006D6F; E none (`SOMA_PROF` +0xE in test images); O its own reserves 0x03006600-0x0300663F and
0x0300675C-0x0300677F and the owner pointer 0x03006DC0; S 0x03006C40-0x03006C4F, 0x03006C60-0x03006CBF and
0x03006CC0-0x03006CD7 (IWRAM) and 0x02019C00-0x02019DFF (EWRAM); O2 inside its round-4 `struct O2`
(0x030065C0-0x030065FF), 0x03006C00-0x03006C3F reserved and unused; P none. Nothing is claimed twice. Patch sites: B's
Fusion 0x08010028 (`soma-omega-swipe`), S's word 0x0879A59C (`soma-sax-boss`); the build's overlap test passes.

### 67.1 Lanes R, B and E

- **R** merged without conflict. **B**: one conflict, `soma.c` `swing_hit`, where lane R's petrify test (Milican's
  Sword, `fz`) and lane B's `SOMA_MUT_OMEGA_EARLY` both follow the `armour =` line: both kept, lane B's first (it
  changes `armour`; lane R's reads the sprite's own bits). **E** merged without conflict.
- **Where they meet:** lane R's scale reaches lane B's new bosses through `swing_hit` and `attack_box` with no call of
  lane B's (Ridley is weak to Sword: the Broadsword's hit takes x1.25; lane B's checks want 4 or more a hit, not an exact
  figure). Lane E's DMA copy of his tiles moves every frame's timing; the frame-sensitive bots (`soma-boss-charge`,
  `soma-x-red`, re-tuned by lane E) pass with lanes R and B in.
- The suite (`make test JOBS=10`) at 091e091: **227 unit tests OK** (222 + `test_soma_elements.py`'s 5); **293 emulator
  checks PASS** in one run (280 + lane R's 6, lane B's 5, lane E's 2), none failed (VERIFIED; about 16 minutes with
  other lanes' suites on the laptop, load 30-37).
- `make samus-mode` SHA-1 fd54a1ad5b9348af7246d6d08e5e1f428b9f0156; `make demo` 8011d666b0dbf68ec613eeba5f521798aecedce2
  (VERIFIED, built at 091e091).
- **The MARS budget** (65.2's runs, `timing.py mars-demo`, VERIFIED at 091e091): the heaviest swing frame now leaves the
  heavy draw at line **180** (189 at the base), crouched 171 (178); `SW_BURN` 1500 **no lag** (14 frames off at the
  base), 2000 11 frames off, 2500 20, 3000 23. **The margin is about 15-20 scanlines**, 5 more than round 4's end: lane
  E's DMA copy of his frame in the V-blank (3 lines, 14 by the CPU, `m8-soma-engine-r5.md` 2.1) lets the main loop start
  sooner (INFERRED: the draw ends 9 lines sooner; nothing else of lanes R, B and E touches the swing's drawing).

### 67.2 Lanes O and S, and the mirror's red soul through `reds_owner`

- **O**: conflicts in `combat.c` `sc_red_hits` and `sc_stone_hits`, where lane R's `soma_el_set_attack` line met lane
  O's owner test: the owner test first (another owner's soul hurts only the hero and sets no attack of his), then lane
  R's line; `symbols.txt` (both blocks).
- **S**: conflicts in `boss.c` `boss_id` (lane B's round-5 bosses, then lane S's 0xC0), `patches.json` (lane B's
  `soma-omega-swipe`, then lane S's `soma-sax-boss`), `symbols.txt`, `m3-heroes.md` 6 (both kept), and lane S's five
  owner-byte hooks in lane O's files (`combat.c` `sc_red_hits`, `sc_stone_hits`; `souls.c` and `reds.c` `missile_box`;
  `reds.c` `th_screen_pb`): lane O's versions kept, lane S's lines dropped, and `combat.c`'s `MIRROR_OWNS` (no longer
  read) removed.
- **The switch** (`m12-sax-soma.md` 8.1, made here): `mirror.c` keeps a `struct RedOwner` in `struct Mir` +0xC4,
  filled at the fight's start (its six slots at +0x100, the masks at IWRAM 0x03006CC0, the side state at 0x03006C60,
  the hit `own_hit`: `mirror_red_hits` with Cockatrice's freeze from bit 31, setting the slot's mask bit 0 on a hit;
  tiles 0x300, matrices 17-22, row 11, its soul), and `own_begin` / `own_end` call `reds_owner` around every
  `souls_red_*` call (S_X and S_Y still swapped to its place; the hero's middle put in the record each time). The
  transfer of a `reds.c` kind runs under the record and writes the soul's colours (`souls_red_palette`) into row 11.
  `throw_soul` clears its slot's mask as `sc_soul_throw` clears his. MH +0 is still 0xA5 around the calls, a marker
  for the checks.
- **One difference from 8.1's steps:** the test that he wears the mirror's soul stays for the spear and `souls.c`'s
  own kinds (the Bat, the bone, the Merman, Cockatrice): those still draw in his tiles, row 2 and matrix 31 - slot
  (lane O's 14.13), so with another soul worn they would draw his soul's tiles. For `reds.c`'s kinds it is gone: they
  draw where the record says, whatever he wears.
- **Not run:** the mirror throwing a `reds.c` kind (rows 11, tiles 0x300): `soma-sax-souls` throws the Skeleton's
  bone, a `souls.c` kind, and `soma-reds5` part O tests `reds_owner` with the check's own record in RAM, not the
  mirror's. INFERRED from the code that the mirror's Ghost or Axe Armor would draw in row 11 and hurt him through
  `own_hit`; asked of lane S as a check step.
- **The frame time with two Somas** (lane S's `tools/spikes/sax-soma/frametime.py` on the merge of all seven lanes,
  b2160ae: the SA-X's room, MARS, both wearing Claimh Solais, 1,200 frames; VERIFIED here): the mirror 17 main-loop
  frames missed (48 with 6 lines burnt at the end of his update, 86 with 10); Fusion's own SA-X (`OLD=1`) 14 (49, 75).
  The mirror's step at most 12 lines, its drawing 4 (18 with 10 burnt). Lane S had 34 and 32 before lane E's DMA copy
  (`m12-sax-soma.md` 3.2): his own heavy swings in that room still miss a few frames with or without the mirror, about
  half as many as before, and the mirror costs about what Fusion's SA-X did.

### 67.3 Lanes O2 and P; `WAVE_BUILT`

- **O2**: conflicts in `m8-soma-souls.md` (lane O's section 14 and lane O2's 14-19), `m3-heroes.md` 6 and
  `symbols.txt`. **Section numbers:** lane O's round-5 section keeps 14 (its 14.1-14.13, more to come); lane O2's 14,
  the dive kick's beam blocks, is **10.1** here, under the dive kick's own section 10 (its references in `souls.c`,
  `candle_kick.py`, `soma_logic.py`, `m8-soma-souls.md`, `m8-soma-pickups.md` and `m3-heroes.md` changed); lane O2's
  15-19 and the blue souls' lane's 20 on are unchanged. `m3-heroes.md` 6: lane O2's `struct O2` row (+0x14 on filled)
  beside lane O's 0x03006600 row; the rows of 0x03006C00-0x03006D5F (lanes O2, S, R) in address order.
- **P**: one conflict, `tools/README.md`'s boss rows (lane E's note on the charge fight's bot, lane P's on `megax`'s
  `place`: both kept).
- **Where they meet:** lane P's logic counted lane O2's dive kick before either was merged (`DIVE_KICK_BREAKS`, its
  scratch merge with 7d246c3); both are in now. **`WAVE_BUILT`** (`tools/soma_logic.py`, the Reading "counted once
  built"): lane O built the other ten red souls of the lead's twelve, so all twelve but Creaking Skull (blue, not built)
  count; `test_soma_logic.py`'s case now takes Creaking Skull as the soul not built and Nightmare as built.
  `soma-boss-megax`'s `place` and the walker (`soma-walker`, lane P) read the logic and pass.
- RAM: lane O2 none outside `struct O2` (its 0x03006C00-0x03006C3F reserved, unused); lane P none.

### 67.4 State at the first batch

- The suite (`make test JOBS=10`) at b2160ae: **240 unit tests OK** (227 + lane P's 13 in `test_soma_logic.py`); **301
  emulator checks**: 300 PASS in the run and `soma-walk` failed when the tracer was killed at its wall-clock limit
  (110 s, load 45-50 with other lanes' suites); run alone it passes (86 s). So **all 301 pass**, not in one run
  (VERIFIED). 301 = 293 + lane O's `soma-reds5`, lane O2's `soma-souls-yflags` and `soma-souls-blue` (each also
  `-mars-demo`), lane S's `soma-sax` and `soma-sax-souls`.
- `make samus-mode` SHA-1 **6ad437c056fb4e8079d235e7ef10490efb373b3e**; `make demo`
  a0eb5e57944d9fe0ff177a82954cbc8b31bcd4bf (VERIFIED, built at b2160ae).
- **The MARS budget** (65.2's runs at b2160ae, VERIFIED): unchanged from 67.1: the heaviest swing frame leaves the
  heavy draw at line 180 (crouched 171); `SW_BURN` 1500 no lag, 2000 11 frames off: **about 15-20 scanlines**. Lanes O,
  S, O2 and P cost his swing frames nothing measurable in the docking bay.
- Nobody has played this image. The lanes go on committing overnight; later heads are merged in the sections below
  this one's list (67.5 on).

### 67.5 Lane R again (4a7f400) and lane S again (01462d3)

- **R** at 4a7f400 (the lead's notes of 2026-11-20: shells turn his attacks away, the Ripper, every hit sings, the
  damage scale measured; `m11-soma-elements.md`): merged as 1b47a98; one conflict, `m3-heroes.md` 6 (lane R's
  `struct El` row, now +0x17..+0x1A used; lanes O2's and S's rows kept). RAM inside lane R's range.
- **Where they met: `soma-levelup`** (both bases) failed: "the song started on frame 0 was 158". Every hit of his now
  plays Aria's hit song (lane R), and on the kill's frame the hit song (158, a Slash weakness in Sector 1; Aria's player
  3, Fusion's group 4) starts after LEVEL UP (188, player 2, group 3). Both play, as in Aria (read: each song's player in
  Aria's song table), but the check read only `sound.c`'s last-started id. **Changed** (e21a0f1): the check reads every
  group whose header word (`sound.c` SRC) changed on the sign's frame and wants 188 among them. PASS on both bases;
  mutation `none` still FAILS (VERIFIED).
- **S** at 01462d3 (the mirror's Slime, Mandragora, Buer, Flying Armor and sounds, `m12-sax-soma.md` 12): merged as
  1ef9568. Conflicts in `mirror.c`, where lane S's new branches met the owner record switch (67.2), resolved by lane
  S's rule (its notes): `struct Mir` +0xC4 (lane S left it free) holds the owner record; `throw_soul` throws the Slime,
  Mandragora and `reds.c`'s kinds whatever he wears and the spear and `souls.c`'s kinds only while he wears the same
  soul; `mirror_transfer` runs lane S's `own_transfer`, then `reds.c`'s kinds under the record (tiles 0x300, row 11),
  then the shared branch. `MH.shared` (Mh +0xD, new) marks only the spear and `souls.c`'s kinds, which draw from his
  tiles and row 2. Lane S's Slime and Mandragora (also tiles 0x300-0x30D, 0x320-0x32D, row 11, only while the mirror's
  soul is one of them) never call `reds.c`, so the record set around them is harmless (lane S). New OBJ in room 13
  only: tiles 0x240-0x247, 0x260-0x267 and row 9 (lane S). RAM: nothing new outside lane S's `struct Mh` and
  `struct Mir`.
- **Where they met: `soma-sax-slime`'s step `axe`** (lane S's, written for this branch: his and the mirror's red soul
  poked to Axe Armor mid-fight) failed: "no slot of the mirror's held reds.c's Axe Armor". The owner record's soul was
  filled once, at the fight's start, so lane O's step ended each axe as a soul the record did not run. **Changed**
  (25cb848): `own_set` puts the mirror's soul in the record every time. The step passes: a mirror slot holds 0x14 and
  the axe hurts him by Aria's figure, the first run of `reds_owner` with a `reds.c` kind for the mirror (VERIFIED);
  new mutation `owner` (`REDS_MUT_OWNER_IGNORED`: the record never seen) FAILS it ("no hit of the mirror's on him").
- The suite (`make test JOBS=10`) at 1b47a98: 240 unit tests OK; of 303 checks 273 PASS, 4 failed (`soma-levelup`
  both bases, above; `fusion-elevator` and `-mars`, the runner's wall-clock limit) and 26 never reported (a killed
  tracer ended their job groups, as lane E warned). Those 30 run again: all PASS. At 1ef9568: 240 unit OK; 304 of 305
  PASS in one run, `soma-sax-slime` as above; after 25cb848 it and the other mirror and red-soul checks (`soma-sax`,
  `-souls`, `-mandragora`, `soma-reds5` both bases, `soma-levelup`) PASS. So **all 305 pass**, not in one run
  (VERIFIED). 305 = 301 + lane R's `soma-shells` (`-mars-demo`) + lane S's `soma-sax-slime` and `soma-sax-mandragora`.
- `make samus-mode` SHA-1 23722d002aa5e634c5ff88035848debe353e1aad (VERIFIED, built at 25cb848).

### 67.6 Lanes E (dc75c95), O3 (003ff6d) and P (d26974a) again

- **E** at dc75c95 (the lead's eight notes of 2026-11-20, `m8-soma-engine-r5.md`): merged as 08e4394. Conflicts:
  `soma_gfx.c` (lane E's bonk pieces' transfer beside lane S's mirror transfer: both), `sound.c` (lane E's `play_on`
  routing, his menu's sounds on Fusion's group 5 since the pause freezes group 2, with the `play` wrapper; lane R's
  `soma_snd_hit` after it, through `play`, so his hit songs keep their Aria player's group), `symbols.txt` (both;
  `soma_f_screen_shake_v` and lane B's `sa_ScreenShakeStartVertical` name one address), `tools/README.md` (both).
  RAM: `struct Bonk` 0x03006D80-0x03006D8F, lane E's range.
- **Where they meet:** lane E's bonk pieces take column 5 of the room's highest free sprite graphics slot (the LEVEL UP
  sign's 0-4, the hit effects' 8-31) and copy `elemfx.c`'s "slot held" test (a standing canister, or Shadow Knight's
  state at 0x030065C2). The blue souls' lane (O2b, not merged yet) moves the knight onto its companion drawer and widens
  that test in `elemfx.c` to any companion: `bonk.c`'s copy is to follow it at that merge.
- **O3** at 003ff6d (lane O's line continued: Mandragora at 50 MP ending in Fusion's Power Bomb explosion, the
  thrower's and Cockatrice's later songs, a thrown soul flying on through a Doppelganger swap, Evil Butcher and Ripper;
  it contains lane O's ffe0269, merged here at 67.2): merged as f677ea7. Conflicts:
  - `combat.c` `sc_soul_throw`: lane E's count of Aria's entities a slot (`aria_count`) and lane O3's mask of free
    slots: both (every slot out holds the soul he wears under lane O3's rule, so the record's variant is right);
    lane E's `aria_count` and lane O3's `out_soul` and `sc_red_cost` side by side.
  - Mandragora's hit: lane O3's `md_hit` (its scream's box, then its blast's), with lane R's element argument
    (`soma_el_red()`) added to its two `attack_box` calls, which lane O3's branch did not have. The blast's own damage
    is Fusion's Power Bomb explosion's, which takes no element of lane R's (INFERRED from the code: a Fusion
    projectile's path, not his).
  - **Section numbers:** lane O3 wrote `m8-soma-souls.md` 15, which lane O2's 15-19 already held: lane O3's is **40**
    here (40.1-40.6), and its 63 references in lane O3's own lines changed (code comments, checks, `tools/README.md`,
    `m3-heroes.md`, this document's 25). Lane O's round-5 line is 14 and 40; lane O2's and the blue souls' lane's are
    10.1 and 15 on.
  - RAM: 0x03006DC4-0x03006DD3 (each slot's soul, the out-soul byte, the live sprite mask moved off `SIDE_FRAC`),
    lane O's range. `soma-reds5`'s owner part now writes its test record at EWRAM 0x0201A000, lane P's `struct Cb` in
    images with `SOMA_PICKUPS`: `soma-reds5` builds without pickups (VERIFIED, its `build_variant` call), so nothing
    meets; `elemfx.c` and `bonk.c` read 0x0201A000 in every image, so in that part the hit effects stand aside, which
    the part does not look at.
- **P** at d26974a (the lead's notes: canisters break by his hit, every soul's text in one banner, Galamoth at once,
  room 24's Kagos gone with Mandragora; the slide in the logic, `SLIDE_BREAKS`, after lane E's eada874): merged as
  33b97f0. Conflicts: `patches.json` (lane P's `soma-pk-touch`, MARS address 0x0806C3B0, 8 B, `SOMA_PICKUPS` only,
  after lanes B's and S's), `symbols.txt`, `tools/README.md` (both). RAM: `struct Ht` 0x03006520-0x03006533, lane P's
  reserve. `WAVE_BUILT` as 67.3.
- The suite (`make test JOBS=10`) at 33b97f0: **243 unit tests OK** (lane P's 3 more); **307 emulator checks PASS in one
  run** (305 + lane O3's `soma-reds5b`, also `-mars-demo`), none failed (VERIFIED; the laptop quieter, load 5-20).
- `make samus-mode` SHA-1 **64c8268c9759ed5395394fc37063e46235ccbb07**; `make demo`
  395c0bb64f410a10cc1a69a56ef439ba0fae240b (VERIFIED, built at 33b97f0).
- **The MARS budget** (65.2's runs at 33b97f0, VERIFIED): the heaviest swing frame leaves the heavy draw at line 181
  (180 at 67.4), crouched 171; `SW_BURN` 1500 no lag, 2000 11 frames off: still **about 15-20 scanlines**.

### 67.7 Lanes R (5b1a925), B (8c2a307) and M2 (8950223)

- **R**, final head 5b1a925 (7eb820f: the same rules made cheaper; 5b1a925 takes 67.5's `soma-levelup` in place of
  lane R's own fix, so the merge has one): merged as 7612425 without conflict.
- **B** at 8c2a307 (f5cefb3: Nightmare's gravity slows him, his thrown souls do not fall; 8deac88: his HUD's labels from
  precomputed masks and his HP block drawn only when it may differ, the lag in Serris's, Nettori's and Nightmare's
  rooms and Sector 4; 8c2a307 its write-up): merged as 1e24a56. Conflicts: the directives (lane B's entry on
  Nightmare's gravity after the lead's notes of 2026-11-20, by time) and `tools/README.md`'s rows (both). RAM:
  0x03006D70-0x03006D7C, lane B's range.
- **M2** at 8950223 (the lead's notes on his menu and the Doppelganger: the set's mark beside the HUD, EQUIP switches
  sets, Aria's item sounds, the Rune Ring; `m9-soma-menu.md` 9, `m10-doppelganger.md` 10): merged as 1c964e5.
  Conflicts: `hud.c` (lane B's labels and lane M2's mark: both, the mark after the labels; `put_glyph` built for the
  mark as well as for lane B's slow mutation), `sound.c` (lane O's soul songs, then lane M2's `soma_snd_voice`; lane
  E's routing kept), `m3-heroes.md` 6, `tools/README.md` (both). RAM: 0x03006E40-0x03006E47, lane M2's range. Patch
  sites (Aria 0x085254C4, 0x085254E0, 0x08042E98): `make guards` and the build's overlap test pass.
- **Where they met: `soma-menu-r5`** (lane M2's) failed: no "A" in OBJ tile 0x7A. Probed: the mark's cache (IWRAM
  0x03006E40) said drawn, and the tile held a solid block of colour 0xE. Lane B's fast label path multiplied the colour
  indices `o` and `f` in place (`o *= 0x11111111`), and lane M2's mark, drawn after it in `draw_labels`, took those words
  as indices. **Changed** (cf70743): lane B's block takes copies. `soma-menu-r5` passes.
- **Tile 0x7A and Mandragora's Power Bomb** (the coordinating session's question): Fusion redraws the power-bomb digits
  only when the count's digits or its highlight change (VERIFIED, read `ref/mf/src/hud.c` `HudDrawPowerBombs`,
  `HudUpdateGfx`); lane O3's Mandragora calls `PowerBombExplosionStart` only and changes neither (read: `combat.c`), so
  the mark is not written over; and lane M2's mark compares the tile's checksum each frame and draws itself again.
- The suite (`make test JOBS=10`) at 1c964e5: 243 unit tests OK; 310 of 311 PASS in one run, `soma-menu-r5` as above.
  At cf70743, **243 unit tests OK and 311 emulator checks PASS in one run** (VERIFIED). 311 = 307 + lane B's
  `soma-boss-nightmare-gravity` and `soma-lag` + lane M2's `soma-menu-r5` and `doppel-castle-r5`. Lane M2's pinned
  frame phase (`soma_souls_red.pin_phase`) and lane E's bots held: no frame-phase check flipped.
- `make samus-mode` SHA-1 **8ac85e53668210f57b0812a97ec42c6cf085ae4b**; `make demo`
  e74524ddca9de887cfd89a88d939c9a53b9cdf15 (VERIFIED, built at cf70743).
- **The MARS budget** (65.2's runs, VERIFIED at 1c964e5 and again at 26961e2, the same lines): the heaviest swing frame now
  leaves the heavy draw at line **146** (181 at 67.6), crouched 137; `SW_BURN` 2000, 3500 and 4500 no lag, 5500 11
  frames off: **a margin of about 45-55 scanlines**, from 15-20. Lane B's HUD (34.5 lines of labels a frame before,
  `m8-soma-bosses.md` 11) was most of every frame's cost on the station, his swing frames' too.
- **Two Somas** (lane S's `frametime.py`, the SA-X's room, MARS, Claimh Solais, 1,200 frames, VERIFIED at 1c964e5):
  **0 main-loop frames missed** with the mirror and 0 with Fusion's own SA-X (17 and 14 at 67.2).

### 67.8 Lane O2b, the blue souls' companions (e07bf79)

- **O2b** at e07bf79 (lane O2's line continued from 55f0813: the companion drawer, Witch, Bone Pillar, Cagnazzo and Big
  Golem, the blue souls' songs; `m8-soma-souls.md` 20-26): merged as ea138fd. Conflicts: `sound.c` (lane E's
  `play_on` routing kept; lane O2b's `soma_snd_as`, a song on the group of an Aria player it names, for the player-1
  songs that had no group, now plays through `play_on`), `symbols.txt`, `m3-heroes.md` 6 (rows in address order) and
  `m8-soma-souls.md` (lane O2b's 20-26 before lane O3's 40). `combat.c` merged without conflict: lane O2b's companion
  calls sit inside lane O3's `draw_souls` and `transfer_souls`, under lane O3's wrappers. RAM: 0x03006C00-0x03006C3F
  and 0x03006E00-0x03006E01, lane O2b's.
- **Where they met:**
  - **Lane E's bonk pieces** (`bonk.c`) kept their own copy of `elemfx.c`'s "slot held" test (a canister, or Shadow
    Knight's state); lane O2b widened `elemfx.c`'s to any companion out (`struct Cd` +0, 0x03006C00), since each takes
    the whole slot. `bonk.c` now has the same (INFERRED from the code: no check puts a bonk beside a companion).
  - **The blue souls' songs and lane E's menu group:** `soma-souls-blue-mars-demo` failed every time: Medusa Head's
    0x8C never started (`sound.c` counted it lost; probed: group 2 idle before the press). Lane O2b played the blue
    souls' songs through `soma_snd_menu`, which lane E's routing (17b83b1) now sends to his menu's group 5.
    **Changed** (4870095): `sound.c` `soma_snd_song`, a song on its own Aria player's group; `blues.c` `song()` and
    `souls.c`'s Shadow Knight 0x1A6 and Final Guard 0x13B use it. His menu's sounds stay on group 5. PASS on both bases.
  - **Witch's bolt and lane R's elements:** `soma-souls-witch` (both bases) wanted the bolt's hit unscaled (4) and saw
    9. The bolt's hit goes through `combat.c` `sc_blue_box`, which gives it Witch's elements (`elements.c` `BLUE_EL[5]`
    Holy, read by lane R in Aria's `Skill_Witch_GiantGhost_Use`, not measured), and room 21's Space Pirate is weak to
    Holy by the lead's class rule: x2. **Changed** (4870095): the check takes lane R's table and rule, as
    `soma-souls-sk` does. **For the lead's eye:** whether Aria's Witch bolt carries Holy is read, not measured.
- The suite (`make test JOBS=10`) at ea138fd: 243 unit tests OK; 316 of 319 PASS in one run (the three above). At
  4870095: **243 unit tests OK, 319 emulator checks PASS in one run** (VERIFIED). 319 = 311 + lane O2b's
  `soma-souls-witch`, `soma-souls-bp`, `soma-souls-cag`, `soma-souls-bg` (each also `-mars-demo`).
- `make samus-mode` SHA-1 **e71b40fd61e9a36ff1a89abdc4c6fff7414f6950**; `make demo`
  cd977723431c618bd652c3613084d3e39c5bb70b (VERIFIED, built at 4870095).
- **The MARS budget** (65.2's runs at ea138fd, VERIFIED): unchanged from 67.7: line 146, `SW_BURN` 4500 no lag, 5500
  lags (about 45-55 scanlines). A companion's own cost is only while one is out; the runs have none.

### 67.9 Lane O4, red souls part 2 continued (d0f98be)

- **O4** at d0f98be (lane O3's line continued: Werewolf, Harpy, Une, Needles, Man-Eater, Ukoback, Fish Head, Dryad,
  Biphron, Nemesis's figure, Kyoma Demon, Chronomage's clock, Skull Millione, Flame Demon, Killer Mantle, Gladiator,
  Disc Armor and Killer Doll's throw; `m8-soma-souls.md` 40.7-40.28; it had merged this branch at 4870095 first):
  merged as a9ded90 without conflict.
- **Where it meets:** RAM none new (the addresses in its diff are reads of his own state). OAM matrices: the affine
  souls take 31 - slot as round 4's; the Disc Armor's chain also takes the next slot's ((slot + 1) mod 6). Disc Armor
  allows one disc out (its record's +8 is 1, read in the ROM) and one red soul's kind is out at a time (lane O3's
  rule), so that matrix is free; for the mirror's slots (lane S, through the owner record) they are 17-22 the same
  way. Kyoma Demon writes Samus's invincibility timer (gSamusData +5), which the mirror's hits also read (`mirror.c`
  `hurt_hero`): as for any of Fusion's hits. Its sounds go through `soma_snd_soul` (its own player's group);
  Gladiator's 0x15F is on Aria's player 1, which `sound.c` maps to no group (lane O2b found the same), so it is not
  heard: listed for round 6. `reds.c` `any_sprite` skips the sprites a slot has hit already (about 2.5 scanlines a
  call saved); `soma-boss-charge`'s bot passes. The logic lists no Super Missile soul by built or not, so nothing there
  changes.
- The suite (`make test JOBS=10`) at a9ded90: **243 unit tests OK, 325 emulator checks PASS in one run** (VERIFIED). 325
  = 319 + `soma-reds5c`, `soma-reds5d`, `soma-reds5e` (each also `-mars-demo`).
- `make samus-mode` SHA-1 **8fe6ccb9ad6d2dbeeb175ba323b89a010425b065**; `make demo`
  8e0673751cb74f3f5cf0fea77b4b73d15f6a6018 (VERIFIED, built at a9ded90).
- **The MARS budget** (65.2's runs at a9ded90, VERIFIED): unchanged, line 146, `SW_BURN` 4500 no lag, 5500 lags.

### 67.10 Lane O2c, the last blue souls (5ed30e3)

- **O2c** at 5ed30e3 (lane O2b's line continued: Creaking Skull, its neck turned as Aria's and its bite; Persephone,
  the maid, her box and heal; Devil, Manticore and Curly measured and their elements set in `elements.c` `BLUE_EL`,
  Devil and Curly Slash, Manticore none; Sky Fish measured, a choice for the lead; `m8-soma-souls.md` 27-31; it had
  merged this branch up to 5497be4, taking 67.8's `soma_snd_song`): merged as 7934239 without conflict.
- **`WAVE_BUILT`** (`tools/soma_logic.py`) now holds all twelve of the lead's Wave Beam souls: lane O2c added Creaking
  Skull with its `test_soma_logic.py` case.
- **Where it meets: OAM matrices.** Creaking Skull's head takes matrix 25 (the Giant Ghost's; one blue soul at a time);
  its two other parts take the matrices of the two highest Fusion sprite slots that hold no sprite that frame (Fusion
  turns a sprite with its own slot's matrix, 0-23), only 0-16 in Main Deck room 13 (VERIFIED by reading `blues.c`
  `cd_free_mtx`). So they never meet the LEVEL UP sign's 24, the red souls' 26-31 (lane O4's Disc Armor chain
  included), nor lane S's 17-23 in room 13. RAM: `struct CsPos` 0x03006E04-0x03006E23, inside lane O2b's
  0x03006E00-0x03006E3F; `struct Cs` and `struct Pe` inside lane O2's `struct Cd` range (one companion at a time).
- The suite (`make test JOBS=10`) at 7934239: **243 unit tests OK, 329 emulator checks PASS in one run** (VERIFIED). 329
  = 325 + `soma-souls-cs` and `soma-souls-pe` (each also `-mars-demo`).
- `make samus-mode` SHA-1 **f32ee8dc25f801547120190e764b1e385e2225f1**; `make demo`
  dd661ca5cfe93d376d2cad7ddcdab09f462d5eeb (VERIFIED, built at 7934239).
- **The MARS budget** (65.2's runs at 7934239, VERIFIED): unchanged, line 146, `SW_BURN` 4500 no lag, 5500 lags.

### 67.11 After m1's merge: lane O5, the body souls and the Killer Fish's swim (d460c6b)

- **m1's merge:** the coordinating session merged this branch into `m1/crossing-prototype` as eef1a85 (its tree that of
  092694d, `make samus-mode` f32ee8dc rebuilt in the main checkout) and added 7af4857 (documents); this branch was
  fast-forwarded to 7af4857 (`make samus-mode` f32ee8dc here too, VERIFIED).
- **O5** at d460c6b (lane O4's line continued: Werejaguar, Weretiger and Balore move his body, `soma.c` `struct Body`;
  the Killer Fish swims in water with its 0xDA; the blasts' graphics written up, not built; `m8-soma-souls.md`
  40.29-40.34; it had merged this branch up to 5497be4): merged as 0fbeccc without conflict.
- **Where it meets:** RAM `struct Body` 0x03006DD4-0x03006DDB, in lane O's 0x03006DC0-0x03006DFF after lane O3's
  bytes (to 0x03006DD1: the owner pointer, the slots' souls, `OUT_DIFF`, `LIVE_MASK`, `LIVE_AT`; VERIFIED by reading
  `reds.c` and `combat.c`). Its sounds go through `soma_snd_soul` (each on its own player's group, 67.8). New calls
  between files: `soma.c` `soma_body_begin` (from `combat.c` `sc_soul_throw`) and `soma_liquid_px` (from `reds.c`);
  `soma_gfx.c` leaves out the invincibility flash while the timer is a body soul's. `soma-combat` E and `soma-faults`
  U throw Red Minotaur (48) as the soul not built (lane O4's Weretiger is built now).
- **Seen by lane O5, not changed:** in Aria a throw's pose ends when he lands and the air throw shows pose 49; on the
  station the throw goes on as a ground throw and shows 22 in the air (round 6, lane E's).
- The suite (`make test JOBS=10`) at 0fbeccc: **243 unit tests OK, 331 emulator checks PASS in one run** (VERIFIED). 331
  = 329 + `soma-reds5f` (also `-mars-demo`).
- `make samus-mode` SHA-1 **b6e1f7d4bfafbaa48fe25d9b6ceb2aedb1695aac**; `make demo`
  3b56403509cc8711dcd87ddb6770e310d7a17887 (VERIFIED, built at 0fbeccc).
- **The MARS budget** (65.2's runs at 0fbeccc, VERIFIED): unchanged, line 146, `SW_BURN` 4500 no lag, 5500 lags.

### 67.12 Lane O2d, the familiars (398bb5c), the last lane

- **O2d** at 398bb5c (lane O2c's line continued: Imp, the familiar that flies at enemies; Alastor, the sword that spins
  at them; Death's sickles; the familiars keep their places about him at a door; `m8-soma-souls.md` 32-35; it had
  merged this branch up to 7af4857): merged as bf8fc0d without conflict on m1's 4b4c132 (lane O5's merge, which lane
  O2d's branch did not have).
- **Where it meets:** RAM: the familiar's state from 0x03006C18 in lane O2's `struct Cd` range (one companion at a
  time); Death's third sickle 0x03006E24-0x03006E37, its counts and the door's room and place 0x03006E38-0x03006E3F,
  after lane O2c's `struct CsPos` (to 0x03006E23) and before lane M2's 0x03006E40 (VERIFIED, `blues.c` read). Both of
  lane O2's ranges are full. OAM matrices: 25 while Alastor or a sickle is drawn (one blue soul at a time, as the Giant
  Ghost and Creaking Skull's head); Death's second and third sickles take the matrices of the two highest empty Fusion
  sprite slots, as Creaking Skull's parts (67.10): nothing else's.
- The suite (`make test JOBS=10`) at bf8fc0d: **243 unit tests OK, 337 emulator checks PASS in one run** (VERIFIED).
  337 = 331 + `soma-souls-imp`, `soma-souls-al`, `soma-souls-de` (each also `-mars-demo`).
- `make samus-mode` SHA-1 **65cd5424772d123f00b771c2b5954a83341692e5**; `make demo`
  6b3e1d88b0787d7580a4d23e28d669277e9328e0 (VERIFIED, built at bf8fc0d).
- **The MARS budget** (65.2's runs at bf8fc0d, VERIFIED): unchanged, line 146, `SW_BURN` 4500 no lag, 5500 lags.

### 67.13 State at the end of round 5's integration

- **Every lane merged:** R (elements), B (bosses), E (engine), O, O3, O4, O5 (red souls), S (a Soma in the SA-X's
  place), O2, O2b, O2c, O2d (blue and yellow souls, the dive kick's blocks, the companions and familiars), P (pickups
  and logic), M2 (his menu and the Doppelganger). 243 unit tests and 337 emulator checks, all PASS in one run (67.12).
  The coordinating session merged this branch into `m1/crossing-prototype` twice (eef1a85 at 67.10's 092694d, 5db1044
  at 67.11's 96a6267).
- **The MARS budget:** the heaviest swing frame leaves the heavy draw at line 146 (189 at the base); `SW_BURN` 4500 no
  lag, 5500 lags: **about 45-55 scanlines** (10-15 at round 4's end): lane E's DMA copy of his tiles (67.1) and lane B's
  HUD (67.7). Two Somas in the SA-X's room miss no frame of 1,200 (67.7).
- **Fixed here where lanes met:** the mirror's red soul through lane O's owner record (67.2, 67.5); `soma-levelup`'s
  song read (67.5); his HUD's colour indices (67.7); the blue souls' songs on their own groups (67.8); `bonk.c` beside
  the companions (67.8); the checks `soma-souls-witch` and `soma-sax-slime` (67.8, 67.5). Section numbers: lane O2's
  dive-kick blocks 10.1, lane O3's and lane O4's and O5's red souls 40 (`m8-soma-souls.md`).
- **Open** (none changed here; most in `m8-orchestration.md` 14 for round 6):
  - Aria's player-1 songs (Gladiator's 0x15F; lane O2b's two now on player 2's group, a Reading) (67.9);
  - Witch's bolt carries Holy by lane R's table, read in Aria's code, not measured (67.8);
  - a bonk beside a companion: `bonk.c` stands aside as `elemfx.c` does, not run (67.8);
  - the throw's pose on landing and in the air differs from Aria's (lane O5's finding, lane E's in round 6) (67.11);
  - the blasts' explosion graphics written up, not built; the Devil family needs a hook of lane E's; Sky Fish waits for
    the lead (lanes O5, O2c);
  - `soma-reds5`'s owner part writes its test record at 0x0201A000, which `elemfx.c` and `bonk.c` read as a canister
    in that part only (67.6).
- Nobody has played this image.

## 68. Round 5, lane E: the engine pieces (2026-11-19)

(Unnumbered on its branch, `refs/heads/claude/r5-engine-ac1797`; numbered at round 5's integration, 67.)

Lane E of round 5 (`m8-orchestration.md` 13), written up in `m8-soma-engine-r5.md`. One row a piece:

| Piece | State | What and where |
|---|---|---|
| The Samus Eater pits hold him (`m8-soma-bosses.md` 9.4, 65.5) | **Built, checked** | Fusion's eater pulls the body a pixel a frame and keeps Samus's speed (read, measured); she jumps out. His re-seed stopped him at every pull. A pull of at most a pixel across now keeps his state; he jumps out onto the pillar as she does. Walking out does not work for him (his half walk in the pits' liquid, round 4's water Reading). `m8-soma-engine-r5.md` 1, `soma-eater` (`-mars-demo`, new), mutation `pin` |
| His tiles by DMA (`SOMA_DMA_TILES`, 66) | **On, checked** | The V-blank's copy of his frame takes 3 scanlines, not 14; the Novas' room keeps all its frames standing and walking. `m8-soma-engine-r5.md` 2.1, `soma-cost` part T, mutation `cpu` |
| `soma-boss-charge` and `soma-x-red` re-tuned (65.6: fragile) | **Done, checked with both copies** | The charge fight's bot throws from where he and the eye are (the eye meets a spear only from 100-360 sub-pixels off, measured); soma-x-red puts him before the Gadora instead of walking lane P's platforms. Both pass with the DMA and with the CPU's copy. `m8-soma-engine-r5.md` 2.2, 2.3 |
| The heavy weapon's lag in the Novas' room | **Measured** | Claimh Solais 64 of 308 swing frames (74 with the CPU's copy), the Knife 0 (10); the rest is the weapon's drawing (up to 32 scanlines a frame). The run is recorded so that it can be repeated. `m8-soma-engine-r5.md` 2.4 |
| A door and his red souls (53.6) | **Measured, built, checked** | Aria ends the shared thrower's objects and the Skull Archer at a door; the axe, the Killer Fish, the Blue Crow and Siren go on; the Merman's far drops end by their own off-screen rule. The station now ends the same kinds. `m8-soma-engine-r5.md` 3.1, `soma-souldoor` trials `bone`, `axe`, mutation `on` |
| A second UP+B while a soul's drops are out (45, 53.6) | **Measured: the swing, as built; the limit's count built; checked** | Aria swings at the soul's limit (Merman, Mandragora, Skeleton, Axe Armor); section 6 of `m8-soma-souls.md` was wrong (its own spike shows the swing). Aria counts a soul's entities against its limit, not throws: one axe and one bomb at a time (their records say 3 and 2); the station now counts the same. `m8-soma-engine-r5.md` 3.2, 3.3, `soma-faults` part F, mutations `full`, `count` |
| The lead's note: with Skula, Black Panther under water (2026-11-20) | **Built, checked** | Skula now lifts the water rule's refusal of the panther. `m8-soma-engine-r5.md` 7, `soma-fixes-1118` step `wet`, mutation `skula` |
| The lead's note: Catoblepas in mid-air | **Built, checked** | The breath no longer needs the ground (Aria's does: a Reading over it); in the air it holds him as on the ground while he rises or falls. `m8-soma-engine-r5.md` 8, `soma-stone` step `air`, mutation `ground` |
| The lead's note: the pause menu's sounds after his landing | **Built, checked** | The cause was `sound.c`: his landing and his menu shared Fusion's group 2, which the pause freezes while it plays; his menu's sounds now go to group 5, the pause screen's own. `m8-soma-engine-r5.md` 9, `soma-fixes-1118` step `pause`, mutation `menusnd` |
| The lead's note: his slide breaks beam blocks | **Built, checked** | Shot blocks (behaviours 16-21, 27-31, as lane O2's dive kick) a frame ahead of the slide take the beam's action; other blocks stay walls. Lane P told (the logic). `m8-soma-engine-r5.md` 10, `soma-fixes-1118` step `slide`, mutation `slide` |
| The lead's note: the Hippogryph's head bonk | **Built, checked** | Aria's song 184, a 16-frame vertical shake (Fusion's own amplitude: a Reading), Aria's five pieces from his head. `bonk.c`, IWRAM 0x03006D80-0x03006D8F. `m8-soma-engine-r5.md` 11, `soma-hippo` part B, mutation `bonk` |
| The lead's note: the splash in water | **Built, checked** | Fusion's own splash, as the station draws Samus's: its effect ran for him but his drawing never drew it. His entries equal hers frame by frame. `m8-soma-engine-r5.md` 12, `soma-water` part P, mutation `splash` |
| The lead's note: Mandragora while crouched | **Question to the lead; nothing built** | Aria has no crouched throw (DOWN+UP+B is the crouched swing; UP+B with DOWN let go throws, standing), and the station does the same. A crouched throw needs a button rule: options sent to the coordinator. `m8-soma-engine-r5.md` 13 |
| The lead's note: a red soul's end lag cancelled by the back-dash | **Built (a Reading), checked** | **Aria does not cancel a throw** (measured: the spear, Mandragora, the Merman, the Skeleton). Built as the lead asked: the ground throw takes L as the ground swing does; the soul flies on. `m8-soma-engine-r5.md` 14, `soma-bdcancel` trial `throw-8`, mutation `throw` |

## 69. Integration of round 6 (2026-11-20)

Round 6 (`m8-orchestration.md` 14.3; the lead's answers, `00-lead-directives.md` "round 6's questions answered",
6cf35ab) runs its lanes in their own worktrees from `m1/crossing-prototype` at 92d4f92. The integration merges in its
own worktree, branch `claude/r6-integration-269128`, cut from 92d4f92, with `git merge --no-ff`, in the order the
coordinating session reports the lanes' heads; it does not merge into `m1/crossing-prototype` and does not push. Shared
documents (this one, `m3-heroes.md` 6, the counts in `CLAUDE.md` and `tools/README.md`, `docs/README.md`) are the
integration's.

**The base** (VERIFIED, `make test JOBS=10` at 92d4f92 in this worktree): 243 unit tests OK, 337 of 337 emulator checks
PASS in one run; `make samus-mode` SHA-1 65cd5424772d123f00b771c2b5954a83341692e5 (round 5's end, 67.12), `make demo`
6b3e1d88b0787d7580a4d23e28d669277e9328e0.

| Branch, at | Merge | What |
|---|---|---|
| `claude/r6-swing-scale-20a0c4` d5bd758 (lane R) | 977a602 | his weapon's hits on sprites that are no boss x 3/2 (`numbers.h` `SOMA_SWING_NUM` / `SOMA_SWING_DEN`), souls, bosses and Zazabi's 10 unchanged; Black Panther's dash kills a Ripper (`m11-soma-elements.md` 13-15) |
| `claude/r6-charged-swing-b8a417` 1ffa181 (lane C) | 8da5655 | the charged swing: hold B, full on the 64th frame, x 5 and `WEAK_CHARGE` as Fusion's charged beam, standing, in the air and crouched, Fusion's sounds and glow; B1, the Charge Core-X's spot gives it in place of Vjaya (`m13-charged-swing.md`) |
| `claude/r6-red-souls-06ef1d` 60a8d86 (lane O; code at 8cffdc3) | d63743f | the enemies' sight (`sight.c`, two guarded hooks on Fusion's sprite AI calls): Waiter Skeleton's dish and Killer Doll draw every enemy and the flying X parasites, no boss; Nemesis hides him from their AIs; Chronomage stops them 300 frames with negative palettes and held music; Killer Mantle kills the lead's seven at once; Biphron hits five times as Aria's; the Killer Fish's leap harmless; the blasts end in Fusion's explosion (`m8-soma-souls.md` 41) |
| `claude/r6-red-souls-06ef1d` d344519 (lane O again; code at 929ab65) | e0a140b | Red Minotaur: Aria's axe by its own rule, drawn whole in a free Fusion sprite graphics slot while it is out (or seven halves in the red souls' tiles when none is free), one owner test for the slots (`combat.c` `sc_gfx_slot_held`); every red soul of Aria's now built (`m8-soma-souls.md` 41.8) |
| `claude/r6-red-souls-06ef1d` 7cdedaf (lane O, documents) | 0c72e10 | the slots' owner test agreed with lane O2 (`m8-soma-souls.md` 41.8) |
| `claude/r6-blue-souls-905f04` 0042bc9 (lane O2) | e018254 | Persephone heals only from sprites with health; Death's seven sickles; Sky Fish's prayer at Aria's MP rate, STR only; Devil, Manticore and Curly (his body as the demon, its rush); the pose hook `SOUL_POSE` in `soma_gfx.c` (for lane E to adopt); the companion drawer chooses a slot again while it has none (`m8-soma-souls.md` 50) |
| `worktree-agent-aa18a3744709b3b34` bd2fe76 (lane S; it had merged this branch at 0c72e10 and m1's documents to de4fd15) | 82181ab | the SA-X's monster hurt only by his charged strikes (lane C's `soma_charged_strike()`), its Core-X only by his red souls, both on the bosses' scale (`boss.c`, a Reading); the mirror's dive kick (`m12-sax-soma.md` 13) |
| `m1/crossing-prototype` 2d9603f (documents) | 92a8371 | `m8-orchestration.md` 14.5, the coordinating session's notes for the lead |
| `worktree-agent-af3558a46e2db4a53` 76f0a46 (lane E; it had merged this branch at 0c72e10 and lane O2's 0042bc9) | 6837307 | a throw ends on landing and the air throw shows Aria's pose 49 (no landing lag after an air throw, as Aria); round 5's ground-throw cancel removed; Mandragora from a crouch (UP+B stands and throws, as Aria), and in a one-block tunnel (removed in the quick batch, 69.10: Aria throws no red soul from a crouch); lane O2's pose hook adopted; Aria's player-1 songs played on his group 3 (`m8-soma-engine-r6.md`) |
| `claude/r6-pickups-logic-a83be8` 9ba288d (lane P; it had merged this branch at 0c72e10) | d34c063 | a new Soma starts with Kicker Skeleton (the seed's `start`, with Grave Keeper; lane C's Charge Core-X row kept); the Powamps a wall until Killer Mantle, the Giant Ghost's body or Black Panther's dash; Mega-X's rule takes the charged swing as well as a heavy weapon; the walker to Zazabi's room (`m8-soma-pickups.md` 38-43) |
| `m1/crossing-prototype` 5c35179 (documents) | 50a308e | the lead's answers to round 6's questions and the quick batch (`00-lead-directives.md`) |
| `claude/r6-charged-swing-b8a417` 3c6b1b2 (lane C, batch) | 8fab40b, 092f43b | the charged swing x 3 on every sprite and weapon class (`CHG_MUL` 3); `soma_sax.py` takes lane C's multiplier (69.10) |
| `worktree-agent-af3558a46e2db4a53` cc80a8e (lane E, batch) | 5641fd3 | no red soul thrown from a crouch, as Aria (measured for all 55); the tunnel throw removed (`m8-soma-engine-r6.md` 2.4) |
| `claude/r6-pickups-logic-a83be8` a88751b (lane P, batch) | c6f41f2 | a frozen Powamp is a platform in the logic, an unfrozen one no floor (`m8-soma-pickups.md` 44) |
| `worktree-agent-aa18a3744709b3b34` 3c4c350 (lane S, batch) | f7528a8 | the mirror's Catoblepas petrifies Soma (Aria's state 15); its Alura Une and Persephone heal the SA-X (`m12-sax-soma.md` 14) |

RAM: each lane takes new IWRAM only from its range in the coordinating session's note (`r6-ram.md` in the shared notes:
0x03006E60-0x03006F7F, above the unit's IWRAM code and lane O2d's 0x03006E3F), checked at each merge against the
branch's added addresses in `src/` and `tools/emu_checks/`.

### 69.1 Lane R, the swing scale (d5bd758)

- Merged as 977a602 **without conflict**.
- **RAM:** none new; `struct El` +0x1B (0x03006D5B, sprites the Panther's dash killed) inside lane R's round-5 struct,
  its `m3-heroes.md` 6 row extended by the lane (VERIFIED, the branch's diff read). Lane R's round-6 range
  0x03006F40-0x03006F5F is unused and back with the coordinating session.
- **Where it meets:** lane C's charged swing adds its multiplier on the line after `soma_el_worth` in `soma.c`
  `swing_hit`, where this scale sits: the order agreed (lanes' notes) is lane C's x 5 first, on every sprite, then this
  x 3/2, on sprites that are no boss, both before the per-slot remainder. Checks that assert a swing's exact damage on a
  sprite that is no boss want `soma_elements.swung(...)` (lane R changed `soma-elements`, `soma-balance`,
  `soma-souls-stats`).
- Counts: 243 unit tests; 339 emulator checks (337 + `soma-swingscale`, `soma-swingscale-mars-demo`).
- The suite (`make test JOBS=10`) at bc8910a: **243 unit tests OK, 339 of 339 emulator checks PASS** in one run
  (VERIFIED). `make samus-mode` SHA-1 **cb8d57e674a3abbc4a2c90748d79cc0a40b70b08**, `make demo`
  5a64c4f1e74ca50c99cc59556f8f5821fb479fd4 (VERIFIED, built at bc8910a; the same as lane R's own branch).
- **The MARS budget** (65.2's runs, `timing.py mars-demo`, at c340d07, VERIFIED): unchanged from round 5's end, the
  heaviest swing frame (Claimh Solais standing) leaves the heavy draw at line 146; `SW_BURN` 4500 no lag, 5500 27
  frames off: about 45-55 scanlines.

### 69.2 Lane C, the charged swing (1ffa181)

- Merged as 8da5655. **One conflict**, `soma.c` `swing_hit`, where both lanes added lines after
  `dmg = soma_el_worth(...)`: resolved in the agreed order (both lanes' notes), lane C's `soma_chg_worth` (x 5, every
  sprite) first, then lane R's x 3/2 (sprites that are no boss), both before the per-slot remainder and K. So a charged
  swing on a regular sprite is worth Aria's figure x 5 x 3/2 / 10 and on a boss x 5 / `BOSS_DMG_OUT_K`. `charge.c`
  records the worth x 5 before lane R's scale (`struct Chg` +0xE); lane C's check wants `soma_elements.swung` on
  regular sprites (it reads lane R's helper when present).
- **RAM:** IWRAM 0x03006E60-0x03006E75 `struct Chg` (lane C's round-6 range 0x03006E60-0x03006E7F; 0x03006E76-0x03006E7F
  unused); EWRAM 0x0203F2FF, `struct Dg` +0xF in the Aria unit (`doppel.c`, the struct's spare byte, no one else's);
  his record's status byte +8 bit 0 (VERIFIED, the branch's diff read; rows in `m3-heroes.md` 6 by the lane). No patch
  site, OBJ tile, palette row or OAM matrix.
- **The seed changed here** (B1, the coordinating session's request): `seeds/soma-pickups.json`'s Charge Core-X row is
  `["special", "Charged Swing"]` in place of `["weapon", "Vjaya"]`. **Vjaya is given nowhere now** (lane C's Reading;
  lane P's or the lead's call). Lane P's Kicker Skeleton change goes on the same file.
- **Where it meets:** lane S reads `soma_charged_strike()` (1 while the swing running is the charged swing or a heavy
  weapon's) for the SA-X's monster; lane P's logic counts the charged swing at MARS's Charge Beam spot.
- Counts: 243 unit tests; 343 emulator checks (339 + `soma-charge`, `soma-charge-mars-demo`, `soma-charge-pickup`,
  `soma-charge-keep`).
- The suite (`make test JOBS=10`) at 8da5655: **243 unit tests OK, 343 of 343 emulator checks PASS** in one run
  (VERIFIED; `soma-charge*` with lane R's scale in, `soma-swingscale*`, `soma-pickups-major` on the new seed,
  `save-ownership` and `crossing-progress` among them). `make samus-mode` SHA-1
  **d8245140bdafea36df2a422dc7c850315eef6e60**, `make demo` 9505a3f953c6047aefadb1573b32464fc24e3a4c (VERIFIED, built
  at 8da5655).
- **The MARS budget** (65.2's runs at 24873fb, VERIFIED): the heaviest swing frame leaves the heavy draw at line 147
  (146 before lane C; the charge's per-frame test and the glow's palette test cost about a scanline when not charging);
  `SW_BURN` 4500 no lag, 5500 27 frames off: still about 45-55 scanlines.

### 69.3 Lane O, the red souls' sight and the lead's answers (60a8d86)

- Merged as d63743f **without conflict** (a dry `git merge-tree` first, then the merge).
- **RAM:** IWRAM 0x03006EA0-0x03006EBF `struct Sight` (lane O's round-6 range 0x03006EA0-0x03006EDF; 0x03006EC0-0x03006EDF
  and its round-5 leftover 0x03006DDC-0x03006DFF unused) (VERIFIED, the branch's diff read; row in `m3-heroes.md` 6 by
  the lane). **Patch sites:** Fusion 0x0800E84C (`soma-ai-sec`) and 0x0800E870 (`soma-ai-pri`), longjumps on
  `SpriteUpdate`'s AI calls, the same bytes on every base; `make guards` ok on vanilla, mars and mars-demo, and the
  build's overlap test passes (VERIFIED). Chronomage writes Fusion's own palette buffers (BG and OBJ rows 4, 5, 7-15)
  while its clock is out, not his rows.
- **Where it meets:** lane P's logic counts Killer Mantle passing Powamps (41.4); the hooks let go when he is not the
  hero (8cffdc3). Lane R's scale is on swings only, so lane O's red-soul checks are unchanged by it; lane C's charge does
  not touch the red souls.
- Counts: 243 unit tests; 347 emulator checks (343 + `soma-sight`, `soma-reds6`, each also `-mars-demo`). `soma-reds`
  F and `soma-reds5d` B changed by the lane (the leap harmless, Biphron's waited hits).
- The suite (`make test JOBS=10`) at d63743f: **243 unit tests OK, 347 of 347 emulator checks PASS** in one run
  (VERIFIED; lanes R, C and O together). `make samus-mode` SHA-1 **3a1567c289c7fa019136234e3b5b17ea03c5ad05**,
  `make demo` e1ed80b1e7d1bd4b1528afd35d6f05c1ccacb0df (VERIFIED, built at d63743f).
- **The MARS budget** (65.2's runs at 039b73f, VERIFIED): unchanged by lane O, line 147, `SW_BURN` 4500 no lag, 5500
  27 frames off. These runs' room has few sprites, and lane O's hooks cost per sprite: `soma-cost` (the Novas' room)
  and `soma-boss-charge` pass in the suite above (INFERRED: the hooks' test is a few instructions a sprite while no
  soul of the set is out).

### 69.4 Lane O again, Red Minotaur (d344519, then 7cdedaf)

- Merged as e0a140b **without conflict** (dry `git merge-tree` first).
- **RAM:** IWRAM 0x03006EC0-0x03006ECB `struct Mino` (lane O's round-6 range; 0x03006ECC-0x03006EDF unused). Its owner
  test reads other units' state, writing none of it: `struct Cd` +0, +2 (0x03006C00, 0x03006C02, blue companions and
  Shadow Knight), `struct Mh` +1 (0x03006C41, the mirror), `struct Bonk` +0, +3 (0x03006D80, 0x03006D83), `struct Cb`
  (0x0201A000, +0xBC; playtest images) and the LEVEL UP sign's `struct Lv` (VERIFIED, the branch's diff read).
- **OBJ tiles and palette rows** (taken with the coordinating session's OK, its four conditions): while the axe is out,
  one of Fusion's sprite graphics slots that the room's spriteset leaves free and nobody holds (slot n: OBJ tiles
  0x200 + 0x40 n, row 8 + n; room 21 of Sector 1: slot 6, tiles 0x380-0x3BF, row 14); none in the SA-X's room. Row in
  `m3-heroes.md` 6 by the lane.
- **Where it meets: lane O2.** `combat.c` `sc_gfx_slot_held(slot + 1)` is the one owner test for those slots, and
  `lv_free_slot` passes over the axe's slot. Agreed with lane O2 (lane O's 7cdedaf, merged as 0c72e10, documents
  only; lane O2's branch at 1661cc7): `blues.c` asks only `sc_free_gfx_slot`, and its drawer chooses again whenever a
  companion is out with no slot. At lane O2's merge both `blues.c` `cd_slot_ok` (the LEVEL UP sign, a canister) and
  `combat.c` `sc_gfx_slot_held` stay: neither replaces the other (the coordinating session).
- `soma-combat` E and `soma-faults` U now throw the byte 56 (no soul) where they threw Red Minotaur as the soul not
  built. Counts unchanged: 243 unit tests, 347 emulator checks (`soma-reds6` gained steps R, R1-R3).
- The suite (`make test JOBS=10`) at e0a140b (the code of 0c72e10): **243 unit tests OK, 347 of 347 emulator checks
  PASS** in one run (VERIFIED). `make samus-mode` SHA-1 **d53902728cba7b23bb1b6de7cb2da413a02d0cd3**, `make demo`
  254435d5e20fc849a58917ba46d651e66362c3e5 (VERIFIED, built at 0c72e10).

### 69.5 Lane O2, the blue souls after the lead's answers (0042bc9)

- Merged as e018254. **Conflicts in documents only:** `m3-heroes.md` 6, where lane C's row (0x03006E60) and lane O2's
  (0x03006EE0) were added at the same place (both kept), and `m8-soma-souls.md`, where lane O's 41 and lane O2's 50 were
  both appended after 40 (both kept, 41 first; lane O2 numbered its section 50 so as not to clash). The code merged
  without conflict (`combat.c`, `soma_gfx.c`).
- **RAM:** IWRAM 0x03006EE0 `SOUL_POSE`, 0x03006EE1 `BLUE_MET`, 0x03006EE2 `SF_STR`, 0x03006EF0-0x03006F3F Death's
  fourth to seventh sickles (four `struct DeS`), in lane O2's round-6 range 0x03006EE0-0x03006F3F
  (0x03006EE3-0x03006EEF unused); the Devil's kind's `struct Dv` inside `struct Cd` (0x03006C00-0x03006C3F, lane O2's
  round 5) (VERIFIED, the branch's diff read). No patch site. OAM matrices for the sickles as round 5's (Fusion's free
  sprite slots' matrices, `CD_MTX_FREE`).
- **Where it meets lane O (the free slot):** as agreed (69.4), `blues.c` asks only `sc_free_gfx_slot`, which is
  `combat.c` `lv_free_slot` and passes over Red Minotaur's axe slot; `sc_axe_slot` counts a companion's slot as held
  (`sc_gfx_slot_held` 2); `blues.c` `cd_slot_ok` (the LEVEL UP sign, a canister) stays beside it (VERIFIED, the merged
  code read). The drawer chooses again each frame a companion is out with no slot. **Not run:** a companion and the
  axe out together (no check holds both; INFERRED from the code, as lane O2's 50.7 says).
- **Where it meets lane E:** the pose hook (`soma_gfx.c` `choose()`, after the death and ride branches, before the
  bat, ladder and kick branches; `SOUL_POSE` - 1 an Aria player animation) is lane O2's smallest form, for lane E to
  adopt or replace (50.5).
- **Frame time** (lane O2's 50.2, VERIFIED there): seven sickles seeking in Sector 1 room 21 take the frame's spare
  lines on MARS from 85 (worst 76) to 53 (worst 41). INFERRED: in the rooms the lead found heavy (7-30 spare lines
  before lane B's HUD repair) seven at once could lose frames; `DE_N` is one constant if the lead finds lag (50.6).
- Counts: 243 unit tests; 351 emulator checks (347 + `soma-souls-dv`, `soma-souls-sf`, each also `-mars-demo`).
- The suite (`make test JOBS=10`) at e018254: **243 unit tests OK, 351 of 351 emulator checks PASS** in one run
  (VERIFIED; lanes R, C, O and O2 together; `soma-boss-charge`, `soma-cost` and `soma-swing` among them). `make
  samus-mode` SHA-1 **7abdfba419379460666f97cd6f4f115b9c6c988c**, `make demo` c803f9c904c9b440a5b4a384631fff501e9f66db
  (VERIFIED, built at e018254).
- **The MARS budget** (65.2's runs at 0c0d9fb, VERIFIED): unchanged, line 147, `SW_BURN` 4500 no lag, 5500 27 frames
  off (no blue soul out in these runs; the sickles' own cost is lane O2's 50.2 above).

### 69.6 Lane S, the SA-X's monster and Core-X; the mirror's kick (bd2fe76)

- Merged as 82181ab **without conflict** (dry `git merge-tree` first). Lane S had merged this branch at 0c72e10 (lanes R,
  C and O with Red Minotaur), so its meeting points with lanes R and C in `swing_hit` were resolved on its own branch;
  lane O2 (merged here after 0c72e10) is the only lane it had not seen. m1's documents since 92d4f92 (d63136e, de4fd15
  through lane S; 2d9603f merged as 92a8371) came in with it.
- **Hooks** (each a marked block): `soma.c` `swing_hit` (`mirror_sax_swing`: the monster's weakness is the charged
  beam's only while `soma_charged_strike()`, the Core-X's nothing), `combat.c` `attack_box` (`mirror_sax_soul`: no soul
  hit on the monster, only a red soul's, `ON_MISSILE`, on the Core-X), `sc_red_target` (no red soul aims at the
  monster), `sc_blue_target` (no blue soul aims at either); `boss.c` `boss_id` lists 0xC1 and 0xC2 (the bosses' scale,
  a Reading).
- **Where it meets lane O2** (checked here, VERIFIED by reading the merged code): every blue soul's hit of lane O2's,
  round 6's Persephone, Death's seven sickles and the Devil's kind's rush among them, goes through `sc_blue_box` ->
  `blue_touch` -> `attack_box` with a weakness in `WEAK_ANY` (0x3F, no `ON_MISSILE`), so lane S's test refuses them on
  both; the familiars aim through `sc_blue_target`; the dive kick (`sc_kick_box`, `WEAK_ANY`) hurts neither. Not run: a
  round-6 blue soul at the monster (lane S's `mblue` and `cblue` use Buer).
- **Where it meets lane C:** `soma_charged_strike()` (the charged swing or a heavy weapon's swing); lane S's
  `mcharged` gives his record the charged swing and holds B 70 frames (Aria's figure x 5 / `BOSS_DMG_OUT_K`).
- **RAM:** IWRAM 0x03006C50-0x03006C57 `struct SaxRule` (counters), from lane S's round-5 leftover
  0x03006C50-0x03006C5F (`r6-ram.md`: lane S keeps its leftovers); 0x03006C58-0x03006C5F unused (VERIFIED, the branch's
  diff read). No patch site; no OBJ tile or row.
- **For lane P** (lane S's note): once a new Soma starts with Kicker Skeleton, the mirror kicks only if he also holds
  Malphas (Aria's rule).
- Counts: 243 unit tests; 353 emulator checks (351 + `soma-sax-monster`, `soma-sax-kick`).
- The suite (`make test JOBS=10`) at 82181ab: **243 unit tests OK, 353 of 353 emulator checks PASS** in one run
  (VERIFIED; lanes R, C, O, O2 and S together). `make samus-mode` SHA-1 **c01d0d348f8982f171e9f9b3a1bd9c47c63936ba**,
  `make demo` ff9e8d84e43a8bd2dbe7dd1c6edf15272d302d01 (VERIFIED, built at 92a8371, whose code is 82181ab's).

### 69.7 Lane E, the engine pieces (76f0a46)

- Merged as 6837307. Lane E had merged this branch at 0c72e10 and lane O2's 0042bc9; its `src/` at that merge equals
  this branch's e018254 (VERIFIED, `git diff e018254 424b988`: documents only), so only its own four commits are new.
  **One conflict**, `m3-heroes.md` 6's row 0x03006EE0, where lane E noted its adoption of lane O2's pose hook: lane E's
  version kept (lane O2's row plus the note). The code merged without conflict.
- **RAM:** none taken (VERIFIED, the branch's diff read). Lane E's round-6 range 0x03006E80-0x03006E9F and its round-5
  leftover 0x03006D90-0x03006D9F are unused and back with the coordinating session. No patch site, tile, row or matrix.
- **Where it meets the others** (VERIFIED by reading the merged code): lane C's `CHG_GO` still guards every UP+B test,
  lane E's crouch throw (`sc_crouch_throw`) inside it; lane O2's `SOUL_POSE` hook is the one hook (no second one);
  lane E edited, each marked "round 6, lane E", `reds.c` `glad_step` (lane O4's Gladiator), `blues.c` `song()` (lane
  O2's) and the shared check helper `soma_reds5.py` `throw()`. Lane S's mirror has its own throw in `mirror.c` (it
  calls neither `sc_soul_throw` nor `sc_landed`), so lane E's landing rule does not reach it: **the mirror's air throw
  still shows pose 22 and goes on after it lands** (the coordinating session put it on round 7's list).
- Counts unchanged: 243 unit tests, 353 emulator checks (lane E adds none; it changed `soma-bdcancel`,
  `soma-mandragora` T, `soma-reds5e` S and G, `soma-souls-blue`'s mutation list).
- **For the lead** (lane E's `m8-soma-engine-r6.md` 8): after an air throw every key acts on the landing frame, as
  Aria, not the back-dash alone; in a one-block tunnel only Mandragora is thrown from the crouch (other red souls:
  Aria's crouched swing), a question. **Answered** (the lead, 5c35179: only the souls Aria allows): Aria allows none,
  so the tunnel throw is removed and UP+B there is the crouched swing for every soul (69.10). **Back for Mandragora**
  in round 6's playtest batch (the lead, 2026-11-21: Mandragora with UP+B in a one-tile gap; lane E, `m8-soma-engine-r6.md`
  11; 69.11): in a one-tile gap UP+B throws Mandragora from the crouch, and no input uses UP and DOWN together.
- The suite (`make test JOBS=10`) at 6837307: **243 unit tests OK, 353 of 353 emulator checks PASS** in one run
  (VERIFIED; lanes R, C, O, O2, S and E together). `make samus-mode` SHA-1 **3b146e6223f46809fd737a92e5ea3545088a311f**,
  `make demo` 40bd94f012d6e5b19381e1ad87a7c684ffc81a4c (VERIFIED, built at 6837307).

### 69.8 Lane P, Kicker Skeleton from New and the logic (9ba288d), the last lane

- Merged as d34c063 **without conflict** (dry `git merge-tree` first). Lane P had merged this branch at 0c72e10 (lanes R,
  C, O) and m1's documents to de4fd15; it changes no `src/` and takes no RAM (its 0x03006F60-0x03006F7F unused).
  `python3 tools/soma_pickups.py check` (119 souls each given once, two from New) and `python3 tools/soma_logic.py
  check` (Mega Core-X: a heavy weapon or the charged swing before it) pass on the merged seed (VERIFIED, run here).
- **The seed:** `start` Grave Keeper and Kicker Skeleton; Kicker Skeleton taken out of Sector 4 room 15's canister
  (Shadow Knight, Fish Head and Poison Worm stay there); lane C's Charge Core-X row (`["special", "Charged Swing"]`)
  kept. **Vjaya is given nowhere** (69.2), a placement for the lead.
- **Where it meets the others:** lane O's Killer Mantle list (69.3) is the logic's Powamp rule; lane C's charged swing
  is Mega-X's charge beam in the logic; lane S's mirror kicks only when he also holds Malphas, and **his own dive kick,
  as Aria's, starts only after a double jump** (the lead's rule of 2026-11-19): from New he owns the kick, and it acts
  once he has Malphas (the Quarantine Bay). Lanes O2, S and E's checks, which lane P's suite did not hold, pass with
  the new `start` (the suite below).
- Counts: **254 unit tests** (243 + 3 in `tests/test_soma_pickups.py`, 21 now, + 8 in `tests/test_soma_logic.py`, 34
  now); 353 emulator checks (lane P adds none: steps in `soma-pickups-playtest`, `soma-walk-ledge`; `soma-mode` and
  `soma-quarantine-bay` read his abilities from the seed).
- The suite (`make test JOBS=10`) at d34c063, **every lane of round 6 in**: **254 unit tests OK, 353 of 353 emulator
  checks PASS** in one run (VERIFIED). `make samus-mode` SHA-1 **658da293be58e1c2571917625f1cc72b91071f10**; `make demo`
  40bd94f012d6e5b19381e1ad87a7c684ffc81a4c (as at 6837307: lane P changes no `src/`) (VERIFIED, built at d34c063).
- **The playtest image's two asks, confirmed in that image** (VERIFIED, 2026-11-20):
  - **Kicker Skeleton from New:** the image's own bytes (the Aria unit's `aria_soma_start` table, read at its symbol's
    address in `build/samus-mode/aria-of-fusion-samus-mode.gba`, the souls named from Aria's ROM by
    `tools/soma_pickups.py` `names`) write +0x136 = 0x01, +0x137 = 0x10 and +0x13A = 0x09: ability souls 0 (Grave
    Keeper) and 3 (Kicker Skeleton) owned and switched on. And `soma-mode` (its image SHA-1 658da293, the same as `make
    samus-mode`'s) ran New as Soma through the castle to the station: his abilities there 0x09 (the back-dash and the
    kick; `souls.c`: the dive kick is ability soul 3), no slide; no problem.
  - **The charged swing at the Charge Core-X (B1):** the image's Soma unit table (`soma_pk_major` for MARS's major
    location 2, the Charge Core-X; `soma_pk_things`) gives kind 8, index 0, which `pickups.c` `give` turns into the
    charged swing (`soma_chg_give`). `soma-pickups-major` (the same seed and unit code, with the hero-probe test unit to
    reach the station) saw the Core-X set his record's status byte +8 (payload +0x198, 00 to 01) and the box "Charged
    Swing", "Hold B to charge; let go to strike as a charged beam"; `soma-charge-pickup` charged and swung after it.
    Not done in the playtest image itself: playing to the Charge Core-X (INFERRED from the table read and the two
    checks).

### 69.9 State at the end of round 6's integration

- **Every lane merged:** R (the swing scale, the Panther), C (the charged swing, B1), O (the enemies' sight,
  Chronomage, Killer Mantle, Biphron, the Killer Fish, the blasts, Red Minotaur: every red soul of Aria's built), O2
  (Persephone, Death's seven sickles, Sky Fish, Devil's family, the pose hook), S (the SA-X's monster and Core-X, the
  mirror's kick), E (the throw's landing and pose, Mandragora from a crouch, player 1's songs), P (Kicker Skeleton from
  New, the logic, the walker to Zazabi). **254 unit tests and 353 emulator checks, all PASS in one run** (69.8).
- **RAM taken in round 6** (each in its lane's range, `r6-ram.md`; rows in `m3-heroes.md` 6): C 0x03006E60-0x03006E75
  and EWRAM 0x0203F2FF (the Aria unit's `struct Dg` +0xF); O 0x03006EA0-0x03006EBF, 0x03006EC0-0x03006ECB; O2
  0x03006EE0-0x03006EE2, 0x03006EF0-0x03006F3F; S 0x03006C50-0x03006C57 (its round-5 leftover); R `struct El` +0x1B
  (its round-5 struct). Unused and back with the coordinating session: 0x03006E76-0x03006E7F (C), 0x03006E80-0x03006E9F
  and 0x03006D90-0x03006D9F (E), 0x03006ECC-0x03006EDF (O), 0x03006EE3-0x03006EEF (O2), 0x03006F40-0x03006F5F (R),
  0x03006F60-0x03006F7F (P), 0x03006C58-0x03006C5F (S), 0x03006F80-0x03006FFF (never given). Nothing is claimed
  twice. **Patch sites:** lane O's two (Fusion 0x0800E84C, 0x0800E870); `make guards` ok on every base. **OBJ:** Red
  Minotaur's axe borrows a free Fusion sprite graphics slot while it is out (69.4).
- **The MARS budget** (65.2's runs, `timing.py mars-demo`, at d34c063, VERIFIED): the heaviest swing frame (Claimh
  Solais standing) leaves the heavy draw at line 147 (146 at the base; lane C's charge about a scanline, the others
  nothing measurable on a swing frame), crouched 138; `SW_BURN` 4500 no lag, 5500 27 frames off: **about 45-55
  scanlines**, as at round 5's end. `soma-boss-charge`, `soma-cost`, `soma-lag` and `soma-swing` pass on both bases in
  the suite. These runs hold no soul out: Death's seven sickles' cost is lane O2's own figure (69.5).
- **Fixed or settled here where lanes met:** the order in `swing_hit` (lane C's x 5, then lane R's x 3/2, 69.2); the
  free-slot owner test of lanes O and O2 (69.4, 69.5); lane S's monster and Core-X rule reaching every lane O2 blue soul
  (69.6); lane E's crouch throw inside lane C's `CHG_GO` (69.7).
- **For the lead** (the lanes' own Readings and findings, nothing chosen here):
  - the swing scale x 3/2 on regular sprites (lane R, `m11-soma-elements.md` 13), to judge in play;
  - the charged swing: the glow and sounds a first try; a heavy weapon's charged swing is x 5 of its own worth (lane C,
    `m13-charged-swing.md` 11);
  - **Vjaya is given nowhere** since B1 (69.2, 69.8);
  - **the dive kick from New needs a double jump first** (the lead's rule of 2026-11-19), so it acts once he has
    Malphas (69.8);
  - Death's seven sickles cost about 32 spare lines on MARS in Sector 1 room 21 (69.5);
  - the SA-X's monster and Core-X on the bosses' scale: his hits, and the monster's touch 89 where it was 13 (lane S,
    `m12-sax-soma.md` 13);
  - after an air throw every key acts on the landing frame, not the back-dash alone (kept, the lead, 5c35179); in a
    one-block tunnel only Mandragora was thrown from the crouch (lane E, `m8-soma-engine-r6.md` 8): removed in the
    quick batch, as Aria throws none from a crouch (69.10); back for Mandragora alone in the playtest batch (69.11);
  - the Powamps' rule and Mega-X's charged swing in the logic (lane P, `m8-soma-pickups.md` 43).
- **Open, for round 7:** the mirror's air throw shows pose 22 and goes on after it lands (69.7); a companion and Red
  Minotaur's axe out together not run (69.5); 2/14's and 2/19's white hatches stop the walker (lane P, 42).
- Nobody has played this image.

### 69.10 The quick batch (the lead, 5c35179)

The lead answered round 6's questions after 69.9 and asked: "Implement this real quick and give me a new playtest
image" (`00-lead-directives.md`, 5c35179). Each lane built its piece on 5a47e4d (or 50a308e, which is 5a47e4d with
m1's documents), ran its own checks, and the integration merged the four and ran one suite. Round 6 is merged into m1
after the lead plays (the lead: "After I play").

- **Merges:** m1 5c35179 (documents) as 50a308e; lane C 3c6b1b2 as 8fab40b; lane E cc80a8e as 5641fd3; lane P
  a88751b as c6f41f2; lane S 3c4c350 as f7528a8. None conflicted.
- **Lane C (x 3):** `charge.c` `CHG_MUL` 3 on every sprite and weapon class. **Where it met lane S:** `soma_sax.py`
  held lane C's round-6 multiplier as its own constant 5 (`soma-sax-monster` `mcharged`); with x 3 that step would want
  5 where the swing takes 3. It now imports `soma_charge.LEAD_MULT` (092f43b); `soma-sax-monster` (`mcharged`: Aria's
  68 x 3 / 2 = 102 taken, once) and `soma-charge` PASS on 8fab40b with it (VERIFIED). `m12-sax-soma.md` 13.2 and 13.5
  still say x 5 (lane S's write-up of round 6, before the batch).
- **Lane E:** Aria throws no red soul from a crouch (lane E read the use routine and measured all 55 souls), so the
  tunnel throw of 69.7 is removed (`sc_crouch_throw`, `MD_UP_CROUCH` and the crouched variant of `sc_soul_throw` gone;
  VERIFIED by grep of the merged `src/`); UP+B while he stays crouched is the crouched swing for every soul. 69.7's
  and 69.9's lines on it are marked. (Mandragora's throw in a one-tile gap is back since the playtest batch, 69.11.)
- **Lane P:** logic only: a frozen Powamp (Cockatrice at rest) is a platform over its notch, an unfrozen one no floor;
  the playtest seed's answer is unchanged. Unit tests 254 -> 258 (`tests/test_soma_logic.py` 38).
- **Lane S:** the mirror's Catoblepas petrifies him as Aria petrifies its player (state 15: 15 new presses free him, a
  hit meanwhile costs twice, poses 73 and 74 through lane O2's `SOUL_POSE`); its Alura Une and Persephone heal the SA-X
  on its halved scale, never past 350. **Not built:** its Giant Ghost reflecting projectiles (about 1 aw, mostly in lane
  O's files): round 7; this image goes out without it. **RAM:** IWRAM 0x03006C58-0x03006C5F and 0x03006CD8-0x03006D33
  (`struct MBlue`), both lane S's own leftovers (VERIFIED, the diff read). **OBJ:** in the SA-X's room (Main Deck room
  13) while the mirror is drawn, its clouds and the maid in OBJ 0x340-0x34F, 0x360-, 0x380-, 0x3A0-0x3AF and row 13
  (Fusion's sprite graphics slots 5 and 6). New check `soma-sax-blues` (+1).
- **Slots 5 and 6 in the SA-X's room** (the coordinating session's question; VERIFIED by reading the merged code,
  INFERRED for the running game, not run): every other user of a sprite graphics slot (the blue companions and their
  re-choice, Shadow Knight, the LEVEL UP sign, the element effects, the bonk pieces) asks `combat.c` `lv_free_slot`,
  which gives the highest slot the room's set leaves free that the axe does not hold. The set's used slots run from
  its sprites' first slots by their graphics' length (`gs_set_free`), so with the SA-X's set (one sprite, in slot 0) it
  gives slot 7 or none, never 5 or 6; the axe takes no slot in that room (`sc_gfx_slot_held` 6); broken canisters pick
  their own slots, and the seed has no spot in Main Deck room 13. **One edge case:** Red Minotaur's axe keeps its old
  room's slot until it chooses again at the room change; if a companion chooses first on the frame he enters room 13
  with the axe in flight in slot 7, it could be given slot 6 for that room. Not fixed (rare: the axe, a companion out
  and the door at once); a round-7 item if wanted (mark 5 and 6 held in `lv_free_slot` while the mirror's room is on).
- Counts: **258 unit tests, 354 emulator checks** (353 + `soma-sax-blues`).
- **The suite** (`make test JOBS=10`) at f7528a8, the four pieces in: **258 unit tests OK, 354 of 354 emulator checks
  PASS** in one run (VERIFIED). `make samus-mode` SHA-1 **8bab6808110fb14fd62828f155c56c1e57f45fce** (the same as the
  coordinating session's build of f7528a8, which the lead has); `make demo` 09ce97d799a3b7792e9d47f91e5b729b66f2e685
  (VERIFIED, built at f7528a8).
- **In that image** (VERIFIED, read from `build/samus-mode/aria-of-fusion-samus-mode.gba` at the units' symbols, as
  69.8): a new Soma's start writes +0x136 0x01, +0x137 0x10, +0x13A 0x09 (Grave Keeper and Kicker Skeleton owned and
  switched on); the Charge Core-X (MARS's major location 2) gives kind 8 index 0, the charged swing; `soma_chg_worth`'s
  code multiplies by 3 (`movs r3, #3; muls r0, r3`). `soma-mode` ran on the same image (SHA-1 8bab6808): his abilities
  at the station 0x09, no problem; `soma-charge` judged his charged hits at x 3 and passed. The dive kick acts once he
  has Malphas (69.8).

### 69.11 Round 6's playtest batch (the lead's notes of 2026-11-21)

Round 6 was merged into m1 as 8f3fcbc (its tree that of 69.10's tested f7528a8), and the lead played its image
(8bab6808) and sent about forty notes (`00-lead-directives.md`, 2026-11-21; `m8-orchestration.md` 15). They went to the
lanes owning the code as one batch: each lane built from m1 at 90c1df1 (or later), ran its own checks, and the
integration merged its heads into this branch (fast-forwarded to m1's 90c1df1 first) and ran one suite for the batch.

| Lane, branch at | Merge | What |
|---|---|---|
| O2 0561d0f, 9a7a064, f69e40d, 0d69aec, 05e2375 | a6cc9aa, 7b6fc8b, ba7c7da, e82395f (+ dfe7624), cb64d0e | a companion drawn in the red souls' tiles where no slot is free; the rush souls' colours; Sky Fish's and Alura Une's pictures; the blue souls' multi-hits; Lubicant and Headhunter in his menu and INT (`m8-soma-souls.md` 51) |
| O 97931ab, 489fa45, 16e2173 | 8a66e43, 781d0d7, 22ae745 | Mandragora hurts only by its Power Bomb blast; Bomber Armor's bomb is Fusion's Power Bomb; Chronomage stops all but a dying sprite and his X; the red souls re-hit after Aria's wait; the power-bomb stun cleared at the explosion's end; turned halves drawn double size (`m8-soma-souls.md` 42) |
| O-c 7483697 | 0307fc9 | the curry breaks the blocks it rests on 123 frames after landing (42.10) |
| S 0f5a0d8, 322acbb | 553313b (+ 8da3f58), d816c2d | go mode with no Metroids in the playtest images (five guarded words, samus-mode group); `tools/gomode_save.py` (`m12-sax-soma.md` 15) |
| C 3fe44d2 | 09c8ea0 | the charged swing alone is charge damage (heavy weapons plain; Mega-X's any-weapon rule ends for swings); `soma_charged_overhead()`; `tools/emu_checks/_charged.py` (`m13-charged-swing.md` 12) |
| R 1d5fec1 | 56e86f5 | Gerons; the weapons' multi-hits by a wait per slot; the Giant Ghost kills what her screw attack kills and probes a frame ahead (`m11-soma-elements.md`) |
| P dbeb025 | 569e546 | the logic (the charged swing alone before Mega-X; the dive kick for B.O.X.'s and X-B.O.X.'s rooms; Bomber Armor a Power Bomb source); canisters broken by any damage; the texts (`m8-soma-pickups.md` 45-48) |
| E 72f3499 | ef3220f (+ 46a0570) | the dive kick's hard landing only from 9 frames; R during it the Giant Bat; the air slide by context (a plain jump's DOWN+A kicks: a Reading); Mandragora's gap throw back, no UP+DOWN input; Undine on a rising line; Hippogryph and the bat in water with Skula; the location banner a slot owner (`m8-soma-engine-r6.md` 9-15) |
| B 887b64a | f74e4e5 | Arachnus's rumble knocks him off a ledge; a Core-X takes only red souls with the missile weakness; B.O.X. and X-B.O.X. (a wider opening from above, ten dive kicks, the charged overhead swing); Yakuza's slam; Ridley's grab (`m8-soma-bosses.md` 12) |
| m1 8b0831f, b8e97d8 (documents) | add803b, de93ccf | `m8-orchestration.md` 15.1 |

- **Fixed here where lanes met:**
  - lane S's `fusion_required_metroids_none` was in every image's Fusion unit, so `make demo` and `make demo-mars`
    changed with MARS-only work (CLAUDE.md): fenced `#if AOF_SAMUS_MODE` (8da3f58); `make demo` b59adbf2 and
    `demo-mars` 85499ece as before it (VERIFIED), the playtest image's five words pointing at a 0 (read);
  - `soma_sax.py` `corex` (lanes S and C both rewrote it for charged-only): lane S's loop kept;
  - `combat.c` `screw_touch` (lane R's `wk`, lane P's canister box) and `sc_kick_box` (lane P's canister box, lane B's
    `B6_ATTACK`): both kept; `soma.c` `swing_hit`'s declarations (lane R's weapon wait, lane B's B.O.X. hooks) both
    kept; `soma_mandragora.py`'s mutations (lane O's `screamhits`, lane E's `crouchswing`);
  - documents: `tools/README.md`'s rows resolved row by row against the merge base (a row both lanes added a sentence
    to keeps both), `m3-heroes.md` 6's rows kept with each lane's newest, `m8-soma-souls.md` 42 and 51 both kept.
- **RAM taken in the batch** (VERIFIED against `r6-ram.md`, the branches' diffs read): E 0x03006E80-0x03006E8F; O
  0x03006F40 and (O-c) 0x03006F41-0x03006F46; O2 0x03006EE3-0x03006EE8 (its round-6 range); R 0x03006FA0-0x03006FBB;
  B 0x03006F80-0x03006F95; C, P and S none new. Unused and back with the coordinating session: 0x03006E90-0x03006E9F,
  0x03006F47-0x03006F5F, 0x03006F60-0x03006F7F (O2's batch range), 0x03006F96-0x03006F9F, 0x03006FBC-0x03006FFF.
- **Where they meet, read in the merged code** (not each run together):
  - `attack_box`: lane O's red souls re-hit through `RW` with Aria's N + 1; lane O2's flash test lets `RW` and `CD`
    through an ordinary flash; lane R narrowed `WEAK_ANY` to 0x0B (Gerons; still no `ON_MISSILE`, so lane S's monster
    and Core-X rule and lane B's Core-X rule hold); lane B's B.O.X. opening is tested before the box overlap;
  - the free-slot owner test (`sc_gfx_slot_held`): the axe 1, a companion 2, the sign 3, the bonk 4, a canister 5, the
    SA-X's room 6, lane E's location banner 7; `lv_free_slot` skips the axe's and the banner's; lane O2's fallback
    draws in the red souls' tiles where no slot is free. **Open:** `pickups.c`'s canisters choose their own slots
    (6 and 7) and do not ask about the banner: a canister and a location banner in one room may share slot 7 (not run);
  - **Readings for the lead:** a charged swing that hits a sprite again after its weapon's wait (lane R) is x 3 each
    hit; a plain jump's DOWN+A kicks (lane E) while lane P's logic still asks Kicker Skeleton and Malphas for B.O.X.
    (left until the lead answers).
  Lane B's ten dive kicks with lane R's narrower `WEAK_ANY`: `soma-boss-box` and `soma-souls-dk` PASS on f74e4e5
  (VERIFIED, run here before the suite).
- Counts: **262 unit tests** (258 + lane P's 4: `tests/test_soma_pickups.py` 23, `tests/test_soma_logic.py` 40);
  **360 emulator checks** (354 + `soma-souls-fb`, `soma-souls-fb-mars`, `soma-sax-gomode`, `soma-canister-hits`,
  `soma-boss-arachnus`, `soma-boss-box`).
- **The suite** (`make test JOBS=10`) at 6ce29fa, every lane of the batch in: **262 unit tests OK; 356 of 360 emulator
  checks PASS** in one run (VERIFIED). The four that failed, and what was done:
  - `soma-souls-stats` (and `-mars-demo`): its sprite takes only a charged beam, and since lane C's 3fe44d2 a heavy
    weapon's swing no longer counts as one, so its Broadsword swing was refused. It now swings his charged swing, as
    lane C's other checks do (his record given it, B held 70 frames out of reach, let go in reach; the figure x
    `LEAD_MULT` before `swung()`) (18991b6).
  - `soma-cost` (and `-mars-demo`): his update while walking in the Novas' room took 10.03 lines (MARS demo 10.05)
    against its budget of 10.0. Measured at points of the batch (VERIFIED, the check run in temporary worktrees of
    this branch): 9.80 at m1 90c1df1, 10.00 after lanes O2, O, S, C, R and P (569e546), 10.02 after lane E
    (ef3220f), 10.03 after lanes O-c and B; standing 8.73 throughout; Fusion's game frames 60 of 60 every time (no
    lag). The rise is spread over the lanes, no single cause. On the coordinating session's word the walking budget is
    10.5 (`soma_cost.py` BUDGET, the measurement beside it); trimming his per-frame work is on round 7's list.
  The four re-run alone after the two changes: **all PASS** (VERIFIED). So the batch stands at 262 unit tests and 360
  emulator checks, 356 passing in the one run and the other four passing re-run after the changes above.
- `make samus-mode` SHA-1 **6b11c12c940624ff4810d30363c04400e115c1cb**; `make demo` 210d0e9b232dc96ccaa1bfa7277a6511f7f045fe
  (VERIFIED, built at the head; the image is unchanged by 18991b6 and the budget, which touch checks only).
- **In that image** (VERIFIED, read from `build/samus-mode/aria-of-fusion-samus-mode.gba` as in 69.8 and 69.10): a new
  Soma's start writes +0x136 0x01, +0x137 0x10, +0x13A 0x09 (Grave Keeper and Kicker Skeleton owned and on); the Charge
  Core-X gives kind 8 index 0, the charged swing; `soma_chg_worth` multiplies by 3; lane S's five go-mode words point
  at a 0. `soma-mode` on the same build (the suite's run) found his abilities 0x09 at the station, no problem.
- **The MARS budget** (65.2's runs at the head, VERIFIED): unchanged, line 147, `SW_BURN` 4500 no lag, 5500 27 frames
  off.

### 69.12 Round 6's second small batch (the lead's answers to the playtest batch, defa4f9)

The lead answered the playtest batch's questions (`00-lead-directives.md`, "the playtest batch's questions answered",
m1 defa4f9; merged here as acb52da with m1's documents). Each lane built its piece on 683ab2d (69.11) and ran its own
checks; the integration merged them and ran one suite. Not in m1 until the lead says.

| Lane, branch at | Merge | What |
|---|---|---|
| C 14b9cad | bbb9888 | Mega-X and its shields take only the charged swing; red souls turned away and no longer aimed at its parts (`boss_any_weapon`'s Mega-X answer only in the mutation builds; lane S's mirror kept) (`m13-charged-swing.md`) |
| S e0da034 | 6c12eef | `tools/gomode_save.py` makes a full 100% save by default (`--seed-only` the old) (`m12-sax-soma.md` 15.5) |
| O2 5b72014 | 9a2b0a9 | Black Panther's damage box Aria's 48 x 48 by his facing; the Witch one bolt per repelled shot, up to three (`m8-soma-souls.md` 51.7) |
| E a11b896 | 5b37375 | the dive kick after a double jump again, or straight after a rebound; a single jump's DOWN+A the air slide by a one-tile opening, else the double jump (`m8-soma-engine-r6.md` 16) |
| O-c 546b817 | 3c0546c | the curry breaks at 41 frames (Aria's 123 only under `REDS_MUT_CURRY_ARIA`) (`m8-soma-souls.md` 42.10) |
| B 79cdcb8 | f178b7a | Yakuza's grab as Fusion's for Samus; B.O.X. (0x62) on the bosses' scale (`m8-soma-bosses.md` 12.8-12.9) |
| P c5c5ff7 | caa8a73 | the Gerons in the logic; Hippogryph's text Aria's own again (`make demo` changes) (`m8-soma-pickups.md` 49) |
| R 32871d6 | 0d8895c | a charged multi-hit is charged on its first hit only (`m11-soma-elements.md` 20) |
| R ee8a6fc (a check step only) | 6a3e4bd | `soma-swingscale` step `chargedpirate`: a charged Cutall on a Space Pirate lands once, charged (90), its re-hit takes nothing |

- **Conflicts:** documents only (`m3-heroes.md` 6's rows of lanes B and O2; `tools/README.md`'s rows, by the base).
- **RAM** (VERIFIED, the diffs read, against `r6-ram.md`): O2 0x03006F60-0x03006F77 (the Witch's bolts 1 and 2);
  B `struct B6` to 0x03006F97; R 0x03006FBC (`WREHIT`); the others none.
- **Where they meet, read in the merged code:** lane R's `WREHIT` is set per sprite slot before `need`, and lane S's
  monster rule asks `soma_charged_strike()` in the same slot's test, so a re-hit on the SA-X's monster is a plain beam
  and refused; lane E's kick after a double jump again agrees with lane P's logic (Kicker Skeleton and Malphas for
  B.O.X.) and lane B's `soma-boss-box`. **Not changed:** Black Panther's damage box is Aria's 48 x 48 now, while its
  Ripper kill (lane R's `screw_touch`, lane P's canister break inside it) still uses his body's box.
- Counts: **265 unit tests** (262 + lane P's 3: `tests/test_soma_logic.py` 43); 360 emulator checks (steps only).
- **The suite** (`make test JOBS=10`) at 0d8895c, every piece in: **265 unit tests OK, 360 of 360 emulator checks
  PASS** in one run (VERIFIED). Lane R's ee8a6fc after it (a check step and documents, no `src/` change):
  `soma-swingscale` and `-mars-demo` PASS run alone (VERIFIED).
- `make samus-mode` SHA-1 **cb3049717fe3ccc522fb5f6bd1e5c95057867af0** (the suite's own build of it the same);
  `make demo` 697ccc8686072ebc4e8429f213695ef4f57944c4 (VERIFIED, built at 6a3e4bd).
- **In that image** (VERIFIED, read as in 69.8): Grave Keeper and Kicker Skeleton owned and on from New (+0x13A 0x09),
  the Charge Core-X gives the charged swing, `soma_chg_worth` multiplies by 3, lane S's five go-mode words point at a
  0; the suite's `soma-mode` on it: abilities 0x09 at the station, no problem. The MARS swing margin was not
  re-measured for this batch (`soma-cost`, `soma-boss-charge`, `soma-lag` pass on both bases).

### 69.13 Round 6's third batch (the lead's notes from the second batch's image)

Both playtest batches were merged into m1 as acd5f3c (code = cae016d, `make samus-mode` cb304971); the lead played and
asked to "fix and merge" a third batch (`00-lead-directives.md`, "2026-11-21: the notes from playing the second batch's
image"; m1 5505069, to which this branch fast-forwarded). Three lanes built on 5505069; the integration merged them and
ran one suite.

| Lane, branch at | Merge | What |
|---|---|---|
| P 85ae27e | 110bb57 | Aria's Hard Mode items, Boss Rush prizes and the Chaos Ring in the full save (`tools/gomode_save.py`) and the pool (the ring 1 seed in 32); the playtest seed's rows 70, 76, 79, 88, 90, 112, 116, 120 (the logic's answer unchanged); the ring keeps his MP full (`combat.c` `sc_mp_regen`) (`m8-soma-pickups.md` 50) |
| S e30c034 | 4b7f617 | the mirror: its sword knockback as Aria's, his set followed mid-fight, every weapon class, Cockatrice petrifies him, Chronomage halves his speed, the passage to the monster; the SA-X drawn in the Omega scene (`soma_gfx.c` `sa_hero_transfer` copies the SA-X's frames) (`m12-sax-soma.md` 16) |
| B 3417783 | bc4727f | the final sequence: the Omega's 1-HP swipe throws him to the wall with Samus's speeds, 100 a slash after its X; Fusion's graphics slot 7 and row 15 kept for it during an escape (`boss.c` `boss_fusion_slots`, in `combat.c` `gs_set_free`; the companions choose again), so the escape timer and the gunship's beam show (`m8-soma-bosses.md` 13) |

- **Conflicts:** `tools/README.md`'s rows only (by the base).
- **RAM** (VERIFIED against `r6-ram.md`, the diffs read): S 0x03006FC0-0x03006FDB, B 0x03006FE0-0x03006FEF, P none.
  Symbols: `sa_gSaXPalette` (S), `sa_EventCheckOn_Escape` (B).
- **Where they meet, read in the merged code:** lane B's escape slots go into `gs_set_free`, so `lv_free_slot` (the
  sign, the effects, the bonk, the companions, Shadow Knight), the axe's `sc_axe_slot`, lane E's banner test and lane
  O2's fallback all leave slot 7 to Fusion during an escape. **Open (not run):** `pickups.c`'s canisters choose their
  slots by their own `set_free_slots`, which knows neither the escape's slots nor the location banner (69.11): a
  canister drawn in a room during an escape or under a banner could take slot 7.
- Counts: **271 unit tests** (265 + lane P's 6: `tests/test_soma_pickups.py` 29); **367 emulator checks** (360 + lane
  S's six in `soma_sax6c.py` + lane B's `soma-boss-escape`).
- The suite (`make test JOBS=10`) at bc4727f, the three pieces in: **271 unit tests OK, 367 of 367 emulator checks
  PASS** in one run (VERIFIED). The lead then answered the batch's questions, and three small pieces followed (below).

| Lane, branch at (the follow-up, on bc4727f) | Merge | What |
|---|---|---|
| B 5e6b5a1 | 80e005e | he kneels the moment the Omega's throw lands (`soma.c` `omega_throw_landed`) (`m8-soma-bosses.md` 13.9) |
| S e8692b9 | 8782e7c | the mirror's Chronomage sets the negative palettes through `sight.c`'s own bit; its Cockatrice aims at him from up to 150 px (one marked line in `souls.c` `cock_angle`, 0 for his own beam) (`m12-sax-soma.md` 16.10) |
| P 2583ae2 | daa0a18 | the nine items the lead missed in the 100% save's menu: not reproduced (both saves list all nine); `tools/gomode_save.py`'s Continue session now finds each in his EQUIP lists, mutation `listcap` (`SOMA_MUT_EQUIP_LIST_CAP`, `amenu.c`, test builds only) (`m8-soma-pickups.md` 51) |

- No conflict; no new RAM (lane B's in its range), check or patch site. Counts unchanged: 271 unit tests, 367 checks.
- **The suite** (`make test JOBS=10`) at daa0a18, the batch and its follow-up in: **271 unit tests OK, 367 of 367
  emulator checks PASS** in one run (VERIFIED). `make samus-mode` SHA-1 **030063c7bdba4ce20034932b15cc33488de6c9e2**
  (the suite's own build the same; unchanged by lane P's mutation-only `amenu.c` lines); `make demo`
  93dc3440a4b44a2a1ea958e621614b35ba963af2 (VERIFIED, built at daa0a18).
- **In that image** (VERIFIED, read as in 69.8): Grave Keeper and Kicker Skeleton owned and on from New, the Charge
  Core-X gives the charged swing, `soma_chg_worth` multiplies by 3, the five go-mode words point at a 0; the suite's
  `soma-mode` on it: his abilities 0x09 at the station, no problem.

### 69.14 The final playtest notes (the lead, 524d0d5)

The third batch was merged into m1 as 13eaca7 (code = 5abd28f, `make samus-mode` 030063c7) and the 100% save made on
it; the lead sent "Final playtest notes" (`00-lead-directives.md`, m1 524d0d5, to which this branch fast-forwarded).
Four pieces, each one commit on 524d0d5; the integration merged them and ran one suite.

| Lane, branch at | Merge | What |
|---|---|---|
| Bat d394787 | df677df | the Giant Bat's three easter eggs: in the bat's form B throws Aria's Bat, Blue Crow and Flame Demon sets by Aria's measured rule (`combat.c` `sc_bat_throw`, `sc_soul_throw(3)`) (`m8-soma-souls.md` 52) |
| B a0fa45c | d07673d | the Omega's weak-point box 20 px lower for his attacks alone (swings, the gun's shot, his souls, the hidden-by-parts test), so straight weapons reach it from the floor (`m8-soma-bosses.md` 14) |
| S b0b6906 | 8b4d8d5 | the mirror stays on the screen (a height line; its double jump and Hippogryph need room under it), 16 frames on screen before it attacks, a 16-frame tell before a dive kick or an air swing from above (`m12-sax-soma.md` 17) |
| W bda029d | e775279 (+ 886026a) | Death's Sickle's three 32 x 32 parts all drawn (a packed-tile path for frames of more than two parts, `weapons.c`, `weapons_iw.s` `sw_pack_iw`); the mirror draws every part of a heavy frame, not double size (`m8-soma-weapons.md` 19) |

- **Conflicts:** `m3-heroes.md` 6's rows (lanes W and B, each row changed by one side). **A mistake of mine:** at
  lane W's merge (e775279) a failed resolve left that file's conflict markers in the commit; 886026a resolves them
  (lane W's two rows and lane B's two, by the base); no image was built or sent from e775279.
- **RAM** (VERIFIED against `r6-ram.md`, the diffs read): W IWRAM 0x03006E90-0x03006E9F (`struct Wt`) and its EWRAM
  0x02018000-0x02019B9F (inside its 0x02018000-0x02019BFF); the unit's IWRAM code grows to 0x03006840-0x03006BDB
  (inside `unit.json`'s range); B 0x03006F98-0x03006F9F; S 0x03006D34-0x03006D3F (`struct Ma`, its own); Bat none.
  OAM: Death's Sickle up to 19 entries (lane W).
- **Where they meet:** `mirror.c` (lane S's movement, lane W's heavy-weapon drawing: separate functions, merged
  without conflict); `combat.c` and `soma.c` (the Bat piece's throw and lane B's box: no overlap); `sc_soul_throw` takes
  3 for the bat beside 2 for the crouch (lane E). Lane W measured the MARS margin of its heaviest frame: line 154,
  about 40 lines spare.
- Counts: 271 unit tests; **370 emulator checks** (367 + `soma-bat-egg`, `soma-bat-egg-mars-demo`, `soma-sax-air`).
- The suite (`make test JOBS=10`) at 5990bf9, the four pieces in: **271 unit tests OK, 370 of 370 emulator checks
  PASS** in one run (VERIFIED). Then the lead: "Valmanway should be in the pool as well and playable" (lane W, below).

| Lane, branch at (Valmanway) | Merge | What |
|---|---|---|
| W 563058a (on 5990bf9) | 4d7ba0f | Valmanway drawn and hitting as Aria's (the whip: no attack state, two hits a swing), the mirror drawing it too (`weapons.c` `struct Wv`, `sw_whip_*`; `soma.c`; `combat.c` `sc_whip_worth`; `mirror.c`) (`m8-soma-weapons.md` 20). In the pool already (lane P's Boss Rush prize; the playtest seed places it in Sector 5 room 47) |

- The four pieces were merged into m1 as 9a5c92f (code = 5990bf9, `make samus-mode` e61c774d, sent to the lead with its
  100% save); this branch fast-forwarded to m1 9c845bf before Valmanway.
- **RAM:** `struct Wv` IWRAM 0x030065B8-0x030065BF in lane W's reserve 0x03006540-0x030065BF (`m3-heroes.md` 6;
  `SW_PROF` takes 0x030065B0-0x030065B6 in spike images only; lane O2's `struct O2` from 0x030065C0): nothing claimed
  twice (VERIFIED, read). No conflict; `mirror.c` carries lanes S (b0b6906) and W (bda029d, 563058a) together.
- **The suite** (`make test JOBS=10`) at 4d7ba0f: **271 unit tests OK, 370 of 370 emulator checks PASS** in one run
  (VERIFIED). `make samus-mode` SHA-1 **4e5c1c2c40aeb49c7294481eed57c613c209ccc2** (the suite's own build the same);
  `make demo` a808aacff5f2ec5e1fe5a070872167e2fb0384c6 (VERIFIED, built at 4d7ba0f). In the image (read, as 69.8):
  Kicker Skeleton and Grave Keeper from New, the charged swing at the Charge Core-X, x 3.
- **The lead accepted round 6 as built and asked for the final merge** (`00-lead-directives.md`, latest entry).

