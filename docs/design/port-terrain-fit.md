# Who fits where: terrain fit of both heroes at the boundaries (spike SP-15)

Date: 2026-11-11 (one-hour push). Scripts: `tools/spikes/terrain-fit/`. Outputs: `build/terrain-fit/`.
Answers architecture AD-17 / AD-39 ("does Soma fit Fusion's 32 px tubes and 16 px passages?") and feeds AD-33
(swap predicates) and the randomizer's `arrival_free` rule.
Tags: **VERIFIED** (measured in mGBA 0.10.5 through the runner, or read from the ROM, in this session),
**INFERRED**, **ASSUMED**. Nothing here ran on hardware.

## Short answer

- **Soma fits Fusion's 32 px corridors standing, and its 16 px passages only by chaining slides.** He is blocked
  standing by a 24 px gap and passes a 32 px gap; one slide carries him 18 px into a 16 px tunnel and leaves him
  crouched; repeated DOWN+A presses carry him through 160 px of 16 px tunnel. Walking and back-dashing never enter a
  16 or 24 px gap. Nothing gets him through 8 px. VERIFIED (`soma_gaps.py`, Aria engine).
- **At all 34 Fusion boundary ends, the grid model gives Soma the same verdict as Samus**: 27 ends open standing (one of them
  only once its breakable blocks are open), 6 ends need the low form (Samus's ball, Soma's slide chain) or are
  one-way by design, and 1 end the model cannot resolve even for Samus. So geometry alone closes no Fusion boundary to Soma, provided the Soma port in Fusion
  supports slide-chaining, elevators and the block side effects (crumble, shot blocks). INFERRED from VERIFIED
  room data; the model is coarse (section 4). **Caveat (verification):** in the Fusion model Soma and Samus have
  the same body (1 block wide, 2 high, 1 low) and differ only in jump height, so "same verdict" is close to true by
  construction; Soma's 17 px width and the fact that a slide is a ground move, not a ball that can drop down a
  1-block shaft, are not modelled.
- **All 16 Aria transition rooms (32 ends) fit Samus standing**; the smallest vertical opening in any of them is
  48 px. Of the 32 neighbour rooms, 16 could be checked (the model passes native Soma there): Samus fits all 16
  standing except **05-01 (Floating Garden, beyond 00-27's right door), which she passes only as a ball**. INFERRED.

## 1. The boxes

### Soma (Aria engine, measured)

Method: the control savestate from the Soma-in-Fusion study (first castle room, flat floor at y=704) keeps its
collision tileset decompressed in EWRAM (`0x0200E0D0`, layer metadata +2 bit 1, per
`feasibility-samus-in-aria.md`). `soma_gaps.py` writes an 8 px-thick solid ceiling into that RAM copy, in tiles that
occur only over x=128..287, at gaps of 8 to 40 px, and drives Soma from the left wall. `soma_shaft.py` writes two
walls with a 16 px opening and drops Soma into it. Ability bits 0-2 granted (back-dash, slide, double jump, as the
earlier study mapped them). All VERIFIED unless marked.

| Quantity | Value | Note |
|---|---|---|
| Horizontal terrain extent | stops 8.5 px from a wall face on the left; 8.4 px from a ceiling edge on the right | about 17 px wide in all |
| Standing / walking | blocked by gaps of 8, 16, 24 px; passes 32 and 40 px | terrain height is 25-32 px (Aria collision is 8 px granular, so this is exact enough) |
| Back-dash | blocked by 16 and 24 px, like walking | |
| One slide | enters a 16 or 24 px gap, ends crouched 18 px inside (x 146 for a ceiling starting at 128) | crouched height 9-16 px |
| Chained slides (DOWN+A from crouch, 6 times) | through 16 and 24 px tunnels, 160 px long and onward | not through 8 px |
| Falling into a 16 px wide opening | drops through when within about 1 px of its centre (x 207, 208); lands on the wall tops at 6 px off centre | the floor probe is narrower than the wall probe |
| Jump apex | 51.77 px single, 86.94 px with double jump | matches the study (51.77 / 86.7) |
| Running jump | 82.5 px forward, 58 frames in the air | |
| Slide length (study, re-verified by its review) | 53.62 px at 3.125 px/f | |
| Hurt boxes (study) | 12x28 standing, 12x14 crouched, 16x12 sliding | the terrain box is larger than the hurt box |

### Samus (Fusion's own tables, read from the ROM)

`sSamusCollisionData` (`0x0828D794`, 5 bytes per pose) and `sSamusCollisionOffsets` (`0x0828FCCC`, 7 x {left,
right, top} as s16 sub-pixels, 4 per px). The terrain box row is chosen by **field 1** of the pose's record (the
collision type, mf enum `SamusCollisionType`, used as `sSamusCollisionOffsets[collisionType]` in `samus.c`); field 0
indexes the 8-row draw-distance table instead (`SamusUpdateDrawDistanceAndStandingStatus`). VERIFIED by reading
ref/mf `src/samus.c`, `src/data/samus_data.c` and `src/data/samus/samus_animation_pointers.c`, and by reading both
fields for each pose from the ROM (`build/verify-terrain-fit/boxes.py`).

| Collision type (mf name) | Terrain box | Poses that use it (examples) |
|---|---|---|
| 0 standing | 15 x 31 px (-7.5..+7.5, top -31) | standing, running, landing, using elevator, hanging on ledge |
| 1 mid-air | 15 x 28 | mid-air, hurt, knocked back |
| 2 crouched | 15 x 23 | crouching |
| 3 | 16 x 31 | (not mapped here) |
| 4 spinning | 15 x 23.5 | spin jump, wall jump, space jump, screw attack |
| 5 morph ball | 15 x 15 | morphing, morph ball, rolling, unmorphing |
| 6 morph ball mid-air | 15 x 14 | morph ball mid-air, hurt in morph ball |

So the ball's terrain box is 15 x 15 px and fits a 16 px tunnel; the model's "ball = one block" is right. (An
earlier version of this table took field 0 and gave the ball 23.5 px; that was the draw-distance index.)

Samus's jump numbers come from the earlier study (plain 70.75 px, Hi-Jump 104 px; VERIFIED in its review).

## 2. Fusion: the 34 boundary ends (`fits.py`)

Model: Fusion clipdata decoded from the ROM (RLE, as `world-interleave-review/fusion_clip.py`), mapped through
`sClipdataCollisionTypes` (`0x083F0834`, 176 entries; address from the literal pool of `RoomLoadTileset`
`0x080646E8`). In 16 px blocks: a hero is 2 blocks standing, 1 block low (Samus ball, Soma slide chain); Soma climbs
3 blocks (5 with double jump), Samus 4; gap jumps up to 5 blocks. Breakable blocks are run twice, solid and open.
From the arrival point the hero must reach another door of the room and come back. Elevator ends start from the
elevator's landing. Samus is the control: where the model fails her, it is the model's fault.

| Kind | Ends | Soma verdict (same as Samus at every end) | Measured gap |
|---|---|---|---|
| Elevators (Main Deck 25-30 and 67 with SRX 41, TRO 29, PYR 20, AQA 27, ARC 25, NOC 17, SRX 31) | 14 | **fits** standing, both ways | 4-block (64 px) floor band at the landing; the elevator itself is a mechanism, not geometry |
| Sector tubes SRX48-TRO52, SRX49-PYR38, TRO53-AQA44, PYR37-ARC37, AQA43-NOC36, ARC31-NOC37 | 12 | **fits** standing, both ways | at least 32 px |
| Tube ARC 50 door 123 (to AQA 23) | 1 | **fits** once breakable blocks are open; does not fit if they stay solid | at least 32 px |
| Tube AQA 23 door 77 (to ARC 50) | 1 | **not resolved**: the model fails Samus too (the route needs something the model lacks; not investigated) | - |
| Passage MD 55 door 127 / TRO 24 door 55 | 2 | MD 55: **low form only**, through shot blocks (`0x5B`); TRO 24: **one way** (crumble block `0x5A` over a 1-block-wide shaft) | 16 px |
| Passage MD 68 door 156 / TRO 36 door 83 | 2 | MD 68: **low form only**; TRO 36: **one way** | 16 px |
| Passage MD 62 door 143 / NOC 22 door 45 | 2 | MD 62: **one way** (crumble and screw-attack blocks `0x59`, `0x5A`); NOC 22: in standing, back **low form only** | 16 px |

"One way" here is Fusion's own design (the same for Samus), not a fit problem. VERIFIED (room data read from the
ROM); the verdicts are INFERRED from the model.

What the model does not cover, and what the Soma port must therefore supply (INFERRED):
- **Slide chaining under 16 px ceilings.** This is native Aria behaviour (measured above), but a port has to keep it.
- **Elevators.** Fusion detects elevator tiles inside Samus's pose handler (review N1), so the port must ride them itself.
- **Block side effects:** crumble blocks under his feet, and shot blocks broken by his weapons. Screw-attack,
  speed-booster and bomb blocks need item equivalents; that is randomizer logic, not geometry.
- **Width.** Soma is about 17 px against Fusion's 16 px blocks. He falls into a 16 px opening only when nearly
  centred (Aria engine), so the TRO 24 drop shaft needs the Fusion port to centre him or use a narrower box.
- Hatches, water, hazards and enemies are not modelled.

### Rooms beyond the Fusion ends (`beyond_fusion.py`)

For each door an end room leads to, the room behind it was checked the same way (breakable blocks open): 34
distinct rooms. **Soma gets the same verdict as Samus in every one**: 20 fit standing both ways, 5 are one-way in
Fusion's own design (MD 49, MD 59, SRX 20, ARC 36, NOC 5), and 9 fail Samus as well, so they are not resolved
(MD 30, MD 27, SRX 30, SRX 39, PYR 28, AQA 45, AQA 35, NOC 20, NOC 0). To check that the jump limit is effective at all, the run was repeated with a 1-, 2- and 3-block jump: a
1-block jump loses TRO 56, TRO 33 and ARC 30, while 2 blocks are enough everywhere the model resolves. Soma's
single jump (51.8 px, 3 blocks) therefore has margin on these routes. INFERRED.

## 3. Aria: the 32 boundary ends and their neighbours (`fits.py`, `neighbours.py`)

Model: Aria collision decoded as in `samus-in-aria/collision_census.py` (8 px cells). Samus is 4 cells standing and
2 as a ball, 2 cells wide, climbs 8 cells, gap-jumps 12. Soma, native here, is the control (4 / 2 cells, 3 wide,
climbs 6).

- **Transition rooms (16 rooms, 32 ends): Samus fits all of them standing, both ways, without the ball.** Every
  column of every room has a free vertical run of at least 48 px (the script takes, per column, the longest free run
  and then the minimum over columns; it is not measured along the walked floor path). INFERRED from VERIFIED ROM
  data. Soma, the control, walks through all 32 ends in the emulator (`aria-bounds` PASS, see Independent
  verification): VERIFIED for Soma, not for Samus.
- **Neighbour rooms:** 16 of 32 were checked; the other 16 fail even for native Soma, so they are not evaluated
  (vertical doors, door placement the model misreads, or mechanisms). Of the 16 checked: 15 fit Samus standing.
  **05-01 (beyond 00-27's right door)** needs the ball: Samus without the ball cannot reach its other doors.
  **01-04 (beyond 00-32's right door)**: Samus fits; the model fails the Soma control there. INFERRED.

## 4. What follows for the randomizer

| Boundary | Samus | Soma | Cheapest remedy where it is not open |
|---|---|---|---|
| Fusion elevators (14 ends) | open | open by geometry | none in rooms; the Soma port must ride elevators (code, not edit) |
| Fusion sector tubes (13 resolved ends) | open | open | none |
| Fusion AQA 23 door 77 | open in vanilla play | unknown | re-check by emulator when a Soma proxy exists |
| Fusion one-block passages (6 ends) | ball, plus the vanilla item gates | slide chain, plus the same gates translated | logic: Soma needs "slide available" (ASSUMED innate in Aria; the study found it on ability bit 1); if the port cannot slide-chain, a per-character clip overlay (review A3) or raising the passage to 2 blocks (room edit, which also changes Samus's room) |
| Aria transition rooms (32 ends) | open standing | open | none |
| Aria neighbour 05-01 | ball only | open | logic: Samus needs Morph Ball to go beyond 00-27 right, or a small room edit |

For swap predicates (AD-33): a swap from Samus-as-ball or Soma-sliding to the other hero's standing form must be
refused or deferred under ceilings lower than 32 px; at 16 px both low forms exist, so a low-to-low swap is
geometrically possible. INFERRED.

## 5. Limits and what to do next

- The grid model is coarse (no slopes beyond a step, no hatches, no water, simplified jumps). Where Samus, as the
  control, fails, the verdict is "not resolved". It should be replaced by the real engines once proxies exist.
- Not done: the 10 unresolved Fusion rooms (AQA 23 and the 9 above) (an emulator tour would settle them); Soma's terrain height to
  better than 8 px; Soma's dive kick or Hippogryph.
- How to run: `python3 -I tools/spikes/terrain-fit/fits.py`, then `neighbours.py` and `beyond_fusion.py` in the
  same folder (ROMs only, about 6 s in all); `soma_gaps.py` and `soma_shaft.py` need `DIAMONDSOUL_DIR` and `TF_STATE` set to a copy
  of `build/soma-in-fusion/aria-control.state` at a path without spaces, because the runner splits commands on
  spaces (about 6 s each, one runner session).

## Independent verification (2026-11-11, adversarial pass)

Scripts and outputs: `build/verify-terrain-fit/` (session scripts `ball.py`, `soma_t.py`, `boxes.py`; one log and
screenshots per run). Every emulator run was one session under 60 s in mGBA 0.10.5 (runner or tracer), one at a time.
Fusion x/y below are in sub-pixels (4 per px), as Fusion stores them.

Re-run: `fits.py`, `neighbours.py`, `beyond_fusion.py` reproduce the document's numbers (34 Fusion ends: 27 fit
standing counting the one with breakable blocks open, 6 low form or one way, 1 unresolved; Soma's verdict equals
Samus's at all 34; Aria 16 transition rooms all "fits" with 48 px; neighbours as in section 3). VERIFIED.

Changed:
- **Samus's box table was wrong.** It read field 0 of `sSamusCollisionData`, which picks the draw-distance row. The
  terrain row is field 1. Corrected table in section 1; the morph ball is 15 x 15 px, so the "open point" about a
  23.5 px ball is closed. VERIFIED (decomp reading and ROM read, two methods agree). `fits.py`'s `samus_boxes` is
  fixed to read field 1 and the right pose indices (it used 23 = using elevator for "hanging on ledge" and 28 =
  lowering to hang for "space jumping"); the reachability verdicts do not use these boxes and are unchanged (diffed).
- Short answer: added that in the Fusion model the two heroes have the same body, so equal verdicts are largely by
  construction. Section 3: the "48 px" figure is the per-column longest free run, not the opening along the path.

Emulator checks of six Fusion ends with the end's own hero (cold-boot arrival images, no links):

| End (model verdict) | What happened | Agrees? |
|---|---|---|
| SRX 48 tube, arrival (fits) | Samus walked from x 992 to 286 standing and stopped at the closed hatch at the far side (screenshot `srx48/final.png`); the hatch is not modelled | yes, up to the hatch |
| TRO 53 tube, arrival (fits) | Same: 992 to 286 standing, stopped at the hatch | yes, up to the hatch |
| SRX 48 tube with `soma-proto` (flag `0x03006000` = 1) | Soma walked at 6 sub-px/f (1.5 px/f) to x 280 and stopped at the same hatch (`soma-srx48/`) | yes, Soma fits the tube standing |
| MD 55 passage, arrival (low form only, through shot blocks) | Samus arrives as a ball; rolling right she moves 1 sub-pixel and is stopped by the blocks in the tunnel (`md55/final.png`); UP never unmorphs her | yes: low form, blocks must be broken |
| TRO 24 passage, arrival (one way) | Samus rolls left 1952 to 972, drops as a ball down the shaft to y 1215 and walks out standing to TRO room 56 (`tro24b/`) | outbound yes; the return was not tried |
| NOC 22 passage, arrival (standing in, back low form only) | Samus rolls out, drops, unmorphs (UP works) and walks right until a gate stops her at x 737 (`noc22b/final.png`) | standing yes; the gate is not modelled; the way back not tried |

Aria: `aria-bounds` run into `build/verify-terrain-fit/test/` PASSES: Soma walks through the opposite door of all
32 transition-room ends. VERIFIED for Soma (the model's control).

Not verified, still open:
- **Samus in Aria rooms.** No `samus-proto` run; the 32-end "fits" for Samus and the 05-01 "ball only" verdict
  remain INFERRED from the grid model. Samus's terrain box (15 x 31) is narrower than Soma's (about 17) and she jumps
  higher, so Soma passing is good evidence, but Samus is 31 px tall against Soma's measured 25-32: not a proof.
- **Soma in one-block passages.** `soma-proto` has no ceiling test, slide or crouch box (its own document), so it
  cannot test the "slide chain" verdicts; a run would show nothing about fit. The slide-chain claim rests on the
  Aria-engine measurement only. Not modelled either: a slide cannot drop down a 1-block shaft the way the ball does
  (TRO 24's route drops through one), and Soma's 17 px body needs centring to fall through a 16 px opening.
- The `fusion-bounds` emulator check could not be built into this folder: the shared tree's
  `soma-hero` test unit failed to link at the time (missing `sp_*` symbols); the sessions above used my own images
  (`img5`, `img9`, `soma10`) and the `fusion-horizontal` agent's built images for ends 4, 10 and 13.
- "Reach another door and come back" was not run for any end; the sessions show only the first stretch of each room.
