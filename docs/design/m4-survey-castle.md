# M4 survey: the castle as a place both heroes can roam

> **After the independent verification (2026-11-11, `m4-demo-world.md` section 10).** Walked since this survey: Samus's
> way back from `00-36` to `00-04` is through the pool (a short hop over the low wall at the right-hand steps, a jump
> out at the pool's left wall); `00-05`'s lower floor is not a one-way drop for Soma (from the top of that low wall
> the small ledge to its right, then the two staircases, lead up to `00-06`); both heroes reached the boss room
> `00-10` (it fights and shuts Soma in; Samus with the seed's kit killed the boss with the beam and walked on into
> `00-35`); Samus with no kit does not walk up the right-hand staircase without jumping.

Status 2026-11-11. A survey for the builder who will choose the demo's links and start places. Nothing in `src/`,
`crossings/` or `layout.json` was changed. Scripts: `tools/spikes/demo-survey-castle/`. Outputs, screenshots and logs:
`build/demo-survey-castle/` (git-ignored). Everything ran in mGBA 0.10.5 with its HLE BIOS through
`tools/sram_trace.py`; nothing on hardware. Addresses are vanilla. Room names are `SS-RR` (sector-room).

Claims are tagged **VERIFIED** (the hero walked it in the emulator in this session, run named), **INFERRED** (the
model of section 2, or reasoning from verified facts) or **ASSUMED**.

## 1. Result

- **Soma should begin at the castle's own beginning, `aria:castle-corridor-00-00`.** The cold-boot arrival there is
  sound: he is in control at once, no cutscene, shop, meeting or boss fires in the six rooms walked, and he reaches
  the save room `00-36` in three doors and the boundary room `00-04` in one more. VERIFIED (run A2).
- **The first link should be `bound-00-04-left`** (transition room 00-04, its left door, vanilla neighbour the
  Underground Reservoir's 07-00; the station takes the Reservoir's side). From it the save room 00-36 is two doors
  away for both heroes on both bases. VERIFIED for Soma there and back (D2), for Samus there and the statue save, with
  the mars-demo kit (B3) and with no kit on the vanilla base (C2).
- **Samus cannot leave again through that end today: the wooden door in 00-05 does not open for her from its right
  side.** She stood against it for about 770 frames in one run and 300 in another, walking, firing the beam, jumping and
  re-approaching. VERIFIED (T3, C4; screenshots looked at). Soma opens the same door both ways (D2). 30 of the castle's 32 ends walk into a room that
  holds a wooden door (section 5), so **this one fault decides every castle end for her** and is the first thing to
  build. Until it is repaired no boundary end of the castle is proven two-way for Samus.
- **The second link should be `bound-00-32-right`** (transition room 00-32, the Chapel's side given to the station;
  the hero walks left into 00-26, save room 00-31 three doors away). Model only (INFERRED) for the save; Soma walked
  00-32, 00-26, 00-25 and on into 00-43 (T2, VERIFIED), not into the save room. It lies beyond the Castle Corridor's
  boss room 00-10 as seen from the start, so the two ends give the player a reason to fight through.
- The vanilla base differs for Samus only: with no Morph Ball and a 70 px jump the model gives her 6 rooms from
  `bound-00-04-left` and 20 from `bound-00-32-right` (260 with the mars-demo kit). Her route to the 00-36 save is the
  same and was walked on both bases.

## 2. What was run

| Script | What it does |
|---|---|
| `castle_graph.py KIT` | MODEL. The cell walk of `tools/spikes/hero-gates/aria_gates.py`, extended from "the room behind each end" to the whole castle: a directed graph of (room, door entered by), flooded from each of the 32 ends and from the two test points. Per start: rooms reached, save rooms with the door path, boundary ends reached, rooms with no way back (one-way drops), and the same flood stopped at rooms that hold a boss door. Output `build/demo-survey-castle/graph-KIT.json` and `.log`. |
| `roommap.py SS-RR` | Prints a room's collision classes as text (to plan key presses). |
| `drive.py RUN --hero --base --arrival [--kit mars] STEP...` | EMULATOR. Builds a cold-boot image with the hero units and no links (every door vanilla), powers on into the arrival as that hero and plays key steps; logs room, position, HP and energy per step, screenshots at each room. One tracer session, 58 s limit; the longest run here took 12 s. |

Kits of the model: `soma-new` (jump 7 cells = 56 px, slide), `samus-vanilla` (jump 8 cells, no Morph Ball),
`samus-mars` (Space Jump, Morph Ball). The earlier walkers were re-run through it (it imports `aria_gates.py`'s grid
reader; `aria_gates.json` itself was not regenerated).

**How far to trust the model.** It is a lower bound on what stops a hero, so an upper bound on reach:
- Inherited from `aria_gates.py`: a hero moves sideways in the air without falling, so no gap is ever a gate.
  Breakable walls, boss doors, wooden doors, water, enemies, switches and story flags are not in it.
- It is **wrong at 00-08 / 00-09**: it finds no way between them for any kit, and Soma fell from 00-08 into 00-09 in
  the emulator (F1, VERIFIED). So every figure for `bound-00-07` is too small, and the Dance Hall's "17 rooms, no end"
  for `dance-hall-03-20` may be the same defect. Cause not found (INFERRED: vertical door strips).
- A cold-boot Samus has Fusion's new-game kit on every base; `drive.py --kit mars` writes the seed's status bytes
  (31, 63, 127), 299 energy, 50 missiles and 10 power bombs into her gEquipment by hand. So "Samus on mars-demo" below
  is her kit as the seed gives it, put in place by a poke, not carried from the station.

## 3. The castle's beginning, as built

**Story state at New** (from `m1-aria-track.md` section 3, not re-measured): level 1, the first red soul, event flag
0x20 set, which is the state the opening scenes in 00-00 leave. Seen in this session (A2, D2, VERIFIED): arriving in
00-00, 00-04 or 00-32, Soma is in control at the first sampled frame, and no cutscene, dialogue, shop or lock fired in
00-00, 00-03, 00-05, 00-36, 00-04, 07-00, 00-07, 00-08, 00-09 (top), 00-32, 00-26, 00-25 or 00-43. The shop and the
meetings of the vanilla game were not looked for elsewhere (ASSUMED absent until their rooms are walked).

The rooms around the start (doors read from the ROM by `castle_graph.py`; INFERRED layout, VERIFIED where walked):

```
00-01 warp - 00-02 (2x4)
               |
00-00 start - 00-03 (5x1, wooden door) - 00-05 (2x2) upper - 00-06 (3x1) - 00-09 (2x6) - 00-10 BOSS ROOM - 00-35 ...
                                          00-05 lower:                       | top
              07-00 Reservoir - 00-04 - [wooden door] pool - 00-36 SAVE     00-08 - 00-07 - 03-14 Dance Hall
```

- 00-05 is two floors. The upper floor joins 00-03 and 00-06. The lower floor has the wooden door and 00-04 on the
  left, a water pool 288 px wide with a one-way platform over it, and the save room 00-36 on the right. A gap in the
  upper floor drops to the lower floor; steps and 32 to 48 px ledges lead back up (INFERRED from the collision map,
  not walked upward by either hero).
- West of the boss room 00-10 (two boss doors) there are 11 rooms: 00-00 to 00-09 and 00-36, with one save room, one
  warp room and two boundary rooms (00-04, 00-07). INFERRED from the door graph. A new Soma who enters 00-10 meets the
  corridor's boss; that the doors lock is ASSUMED from the vanilla game, not walked.

## 4. Verified routes (keys as given to `drive.py`; frames at 60 per second)

`K:N!` holds K up to N frames and stops at a room change; `K~A/h/r` taps A (held h, released r; default 18/6).

| Run | Hero, base, arrival | Keys | Result |
|---|---|---|---|
| A2 | Soma, mars-demo, `castle-corridor-00-00` | `RIGHT:300!` `RIGHT~A:1500!` `RIGHT:100` `LEFT:150` `RIGHT~A:900!` `RIGHT:70` `save` `LEFT:300!` `LEFT~A:900!` `LEFT:300!` | 00-00, 00-03 at frame 66, 00-05 at 1393 (HP 320 to 292, one enemy), drop to the lower floor, 00-36 at 2264, statue save done at 2800 (HP 277 to 320, chip written), 00-05 at 2954, 00-04 at 3456, 07-00 at 3672. VERIFIED |
| D2 | Soma, mars-demo, `bound-00-04-left` | `RIGHT:300!` `RIGHT~A:900!` `RIGHT:70` `save` `LEFT:300!` `LEFT~A:900!` `LEFT:300!` | 00-05 at 221, 00-36 at 841, save done at 1377 (HP 313 to 320), 00-05 at 1531, 00-04 at 2057, out of its left door at 2274 (the door a link would carry). VERIFIED there, save, back and out by the same end |
| B3 | Samus, mars-demo + kit, `bound-00-04-left` | `RIGHT:250!` `RIGHT:250!` `RIGHT~A/6/50:500!` `x=116` `save` | 00-05 at 153, into the pool (x 213), out by its right steps, 00-36 at 773, statue save done at 1307 (prompts answered, chip written; energy stays 296: statues do not heal her). VERIFIED |
| C2 | Samus, vanilla, no kit, same | same | 00-05 at 151, 00-36 at 771, save done at 1305, energy 96 of 99. VERIFIED |
| C4, T3 | Samus, vanilla, after the save | `LEFT:400!` `LEFT~A/22/8:600!` `RIGHT:30` `LEFT:300!` then `LEFT~B/4/20:240!` `LEFT~A/22/8:90!` `LEFT:200!` `RIGHT:40` `LEFT:200!` | back into 00-05, over the pool with full jumps, onto the ledge above the door, down, and then **x 23 beside the closed wooden door, 300 frames in C4 and about 770 in T3**: walking, beam, jumps, a second approach. She does not get into 00-04. VERIFIED blocked |
| B4, B5 | Samus, mars-demo + kit, after the save | `LEFT:400!` `LEFT~A/14/40:110` `LEFT:200` `LEFT+A:30` ... | over the pool's right lip, into the water, to its left wall (x 135, y 445) and no further: one held jump did not lift her the 64 px out. With full-jump taps instead (B3) Space Jump carried her up into the middle of the room. Her way back to the door was not found in the time; not a proof that there is none |
| F1 | Soma, mars-demo, `bound-00-07-left` | `RIGHT:300!` `RIGHT:200` `RIGHT~A:300!` | 00-08 at 220, slow past its wooden door, then down into the top of 00-09 at 546. VERIFIED (and the model is wrong here) |
| D1 | Soma, mars-demo, `bound-00-04-right` | `LEFT:300!` `LEFT:100` `LEFT~A:300` | 07-00 at 219; held at its wooden door about 100 frames, then down the stairs to x 40, y 287. VERIFIED into the Reservoir's first room only |
| T2 | Soma, mars-demo, `bound-00-32-right` | `LEFT:400!` `LEFT~A:700!` `LEFT~A:500!` | 00-26 at 221, 00-25 at 638 (its lower right door), 00-43 at 1018. The save room 00-31 is 00-25's upper right door: not reached with these keys |

Soma's jump and slide were not measured separately; the model's 56 px is ASSUMED.

## 5. Every candidate

Model figures: rooms reached with everything but collision ignored / rooms reached before a room with a boss door.
"Walks into" is the neighbour the arriving hero enters. All 16 Castle Corridor ends arrive standing at y 111 with a
clear screen ahead (m2-boundaries-aria.md; VERIFIED again here for 00-04 left and right, 00-07 left, 00-32 right).

| End | Walks into | Soma new (model) | Samus mars kit (model) | Samus vanilla (model) | Nearest save (doors) | Emulator |
|---|---|---|---|---|---|---|
| `castle-corridor-00-00` | 00-03 | 151 / 58 | 260 / 85 | 7 / 5 | 00-36 (3) | Soma to the save and to 00-04: VERIFIED (A2) |
| `bound-00-04-left` | 00-05 lower | 151 / 58 | 260 / 85 | 6 / 6 | 00-36 (2) | Soma round trip, Samus in and save on both bases: VERIFIED. Samus out: blocked |
| `bound-00-04-right` | 07-00 Reservoir | 151 / 58 | 260 / 85 | 6 / 6 | 07-39 (5), no way back in the model | Soma into 07-00: VERIFIED (D1) |
| `bound-00-07-left` | 00-08 | model wrong (4) | model wrong (4) | 4 | none found | Soma into 00-08 and down into 00-09: VERIFIED (F1). One way: 00-09's top is six screens up |
| `bound-00-07-right` | 03-14 Dance Hall | model wrong | model wrong | 4 | 03-21 if the Dance Hall connects | not walked |
| `bound-00-32-right` | 00-26 | 151 / 41 | 260 / 106 | 20 / 20 | 00-31 (3: 00-26, 00-25, 00-31) | Soma to 00-25 and 00-43: VERIFIED (T2); save room not reached |
| `bound-00-32-left` | 01-04 Chapel | 151 / 41 | 260 / 106 | 20 / 20 | 01-14 (4) | not walked |
| `bound-00-30-left` | 06-33 Clock Tower | 155 / 45 | 260 / 106 | 24 / 24 | 00-31 (6), no way back in the model for Soma | not walked |
| `bound-00-30-right` | 00-23 | as left | as left | as left | 00-31 (5) | not walked |
| `bound-00-29-left`, `-right` | 00-21 / 09-10 | 151 / 41 | 260 / 106 | 9 / 9 | 00-31 (7) | not walked |
| `bound-00-34-left`, `-right` | 04-16 / 00-33 | 151 / 41 | 260 / 106 | 4 / 4 | 00-14 (6) | not walked |
| `bound-00-27-left`, `-right` | 05-01 / 00-19 | 55 / 49 | 260 / 85 | 4 / 4 | 05-12 (3) | not walked |
| `bound-00-28-left`, `-right` | 07-17 / 00-16 | 55 / 49 | 260 / 85 | 10 / 9 | 07-39 (5) | not walked |
| `bound-03-23-left` | 04-03 Inner Quarters | 151 / 12 | 260 / 13 | 3 / 3 | 04-20 (3: 04-03, 04-04, 04-20) | not walked here; `heroes` covers 03-23, 03-20, 03-21 through the demo's own links |
| `dance-hall-03-20` | (test point) | 17 | 21 | 4 | 03-21 (1) | `heroes` (not re-run) |

The "151" and "260" are the model's ceiling, not a promise: the vanilla game gates the Reservoir, the Study and the
Inner Quarters behind souls, and the model has no gaps or water. The "before a boss door" figure is the better guide.

Wooden doors: the room an arriving hero walks into holds a wooden door for 30 of the 32 ends (all but
`bound-06-34-left` and the two Forbidden Area sides of 02-13). VERIFIED by reading the entity lists
(`castle_graph.py` objects). Soma waits about 100 to 150 frames at one and passes (A2, D1, F1).

## 6. Traps and faults

| Where | What | Evidence |
|---|---|---|
| Any wooden door, Samus | Does not open for her approached from the right; she passed 00-05's from the left on arrival. Whether the rule is "from the right" or "towards the transition room" is not known: one door, one direction each. Cause not found (INFERRED: the door reads something of the player entity that her unit does not keep, such as the facing bit) | VERIFIED (C4, T3) |
| 00-05's pool, Samus | She sinks to the pool floor; short hops take her out by the right-hand steps only; the left wall (64 px) stopped a held jump. Enemies swim in it (3 to 6 energy lost per crossing) | VERIFIED (B2, B5) |
| 00-05, Samus with Space Jump | Tapping A carries her out of the lower floor into the middle of the room; the lower doors are then below her | VERIFIED (B1, B3) |
| 00-36 | Samus walks past the statue to x 200 if RIGHT is simply held; the statue answers at x 112 to 117 | VERIFIED (B2 no save, B3 save) |
| 00-10 | The Castle Corridor's boss room between the start and everything east. Doors locking until the boss dies: ASSUMED. Samus has only the beam there today | not walked |
| 00-08 to 00-09 | A drop from the Dance Hall side into the top of the six-screen room; the way up is not walkable for a new Soma (INFERRED) | F1 |
| 07-00 and beyond | The Reservoir needs souls a new Soma lacks in the vanilla game (ASSUMED); the model's five-door path to the save 07-39 has no way back | model |
| 00-03 | One enemy; Soma lost 28 HP walking through with jump taps | VERIFIED (A2) |

## 7. Recommendation, ranked

1. **Soma's start: `aria:castle-corridor-00-00`.** The castle's first room, a save three doors on, a boundary four
   doors on, eleven rooms to roam before the first boss. Works today. Note he arrives at the room's door facing left
   into the entrance hall; a start record facing right would read better (a data change in `crossings/aria.json`).
2. **Link A: `aria/bound-00-04-left`** as arrival and exit, the Reservoir's side going to the station. Soma: proven
   both ways. Samus: proven in and to a save on both bases; out needs the wooden-door repair.
3. **Link B: `aria/bound-00-32-right`** as arrival and exit, the Chapel's side going to the station. Save 00-31 three
   doors in by the model. To be walked by the builder for both heroes before it is relied on.
4. Third choice if a link is wanted that Samus can use both ways before any repair: keep today's Dance Hall pair
   (`bound-03-23-right`, with 03-20 and 03-21), the only castle route `heroes` has walked with her both ways. It is
   not a roamable place (the model gives it no other end).

**To build, in order of what it unlocks:**
- Wooden doors must open for Samus from both sides (`src/samus`). Without it every castle end is one-way for her.
  Small if the INFERRED cause holds; not sized.
- Samus in Aria's water: decide and build what her jump does there (00-05's pool is on the way to the first save).
- A walked route for Samus from 00-05's lower floor to its upper floor (to 00-03, the warp room and the boss), and
  for both heroes from `bound-00-32-right` to 00-31. Not done here.
- The model's defect at 00-08 / 00-09, before its Dance Hall figures are used.

## 8. Not done

- No route was walked for Samus beyond 00-04, 00-05 and 00-36. Stairs, slopes, breakable walls, switches, boss rooms
  and enemies that need a weapon were not tried with her; the task's question "where does she stop and why" has one
  measured answer (the wooden door) and nothing further.
- The ends 00-27, 00-28, 00-29, 00-30 and 00-34, and 03-23's Inner Quarters side, are model only.
- The boss room 00-10 was not entered. No hero died. No crossing was made: every image had no links, so "out by the
  same end" means walking through the door a link would carry.
- The mars-demo kit was poked into a cold-boot Samus; her kit was not carried from the station.
- `make test` was not run: no file under `tools/`, `src/` or `crossings/` other than this spike folder changed.
