# M5 The station's faults: MARS's warp, and what Aria does to Soma when he is hit (2026-11-12)

The repair pass of 2026-11-12 (`00-lead-directives.md`, last section) gave this piece five station items. The lead's
usage ran short and the piece was cut back to item 1 (MARS's "Warp to start?"), which is built and checked below.
Item 2 (Soma being hit) was measured in Aria but nothing was built; items 3 to 6 were not started.

## The lead's question: does a hit knock Soma back in Aria?

Asked: "Does a hit still knock Soma back? Like if he gets hit while he's in the air?"

**On the ground, no. In the air, yes.** VERIFIED in the emulator (`tools/spikes/station/aria_hits.py`: a cold-boot
image into the castle corridor 00-00, Soma native, no hero units; he walks the demo's route 00-00, 00-03, 00-05;
every frame logged; 14 hits by contact). Room pixels (his entity's position plus the camera's), px per frame:

| Hit | Count | What Aria does |
|---|---|---|
| Zombie, on the ground, walking into it (00-03, 7 HP) | 8 | **Not pushed.** His walking speed runs out at 0.5 px/frame (1.5, then 1.0, 0.5, 0): he slides on 3 px past the hit frame. Hurt animation 14 for 27 frames, no control; standing (animation 0) from frame 28 |
| Bat, on the ground, against the closed wooden door of 00-05 (1 HP) | 1 | Not pushed; his speed is 0 at once (he was already stopped by the door). Animation 14, 27 frames |
| Zombie or bat from in front, in mid-air (00-03, 00-05) | 4 | **Knocked back**: 1.5 px/frame away (it falls by 1/128 px each frame) and thrown up at 2.0 px/frame, then ordinary gravity (0.2266 px/frame²). Animation 17 in the air, no control. On landing animation 19 for 28 frames while the speed falls by 0.1875 px/frame to rest, then animation 10 for 6 frames, then standing. 35 to 56 px back in all, about 60 frames without control |
| Bat from behind, in mid-air, against the door (00-05) | 1 | Thrown up at 2.0 px/frame, no sideways move (the push is forwards, into the door: INFERRED); animation 16 instead of 17 |

Screenshots looked at (`build/station/aria-hits-*/`): `ground` hit 0 (Soma in 00-03 in his hurt pose, a zombie's
splash at his feet), `ground` hit 5 and `air` hit 4 (a small purple bat on him at the wooden door of 00-05, the bottom
banner reading "Short Sword"), `air` hit 3 (a bat in front of him in mid-air).

Not measured: a projectile (no Merman shot or skeleton bone reached him on this route), a skeleton, a merman's touch,
an armoured enemy, and which of animations 16 and 17 a hit from behind on open floor plays. INFERRED from the 14 hits:
whether he is pushed depends on whether he is on the ground, not on the enemy.

What the station does today (`src/soma/numbers.h`, stage 4): every hit is the ground flinch (27 frames, animation 14,
no push, his speed set to 0 at once), on the ground and in the air. So **in mid-air the station differs from Aria**: it
should throw him back as above. The lead's rule of 2026-11-12 (relayed by the coordinator: "If a castle hit doesn't
move him, the equivalent station hit shouldn't either") then means: on the ground no push (as today, with Aria's 3 px
slide), in the air Aria's knockback.

**Built 2026-11-12** (a later single-agent session; `src/soma/soma.c`, `soma_gfx.c`, the figures in `numbers.h`):

- In mid-air a hit leaves the hit frame as it was (Aria shows the reaction from the next frame); then he is thrown away
  from the enemy at 1.5 px/frame and up at 2.0, the sideways speed falling by 1/128 px a frame, animation 17 when the
  enemy is in front of him and 16 when it is behind (pushed forwards). Fusion's contact code turns Samus to face the
  enemy before it reports the hit; he keeps his own facing (Aria's 16 for a hit from behind only makes sense so:
  INFERRED). From the landing frame animation 19 for 28 frames while the sideways speed falls by 0.1875 px a frame to
  rest, then 10 for 6 frames, then he stands. No control from the hit to the standing frame (ASSUMED: Aria was
  measured with no key pressed). The state is two bytes of the unit's own range (`SomaState` +0x3E, +0x3F).
- On the ground the flinch no longer stops him at once: his speed runs out at 0.5 px a frame (1.5, 1.0, 0.5, 0).
- Fusion's own knockback request (bosses, the knockback cold) keeps the push the unit had.

Measured again first (`aria_hits.py air`, 2026-11-12): the five mid-air hits as in the table above (the first, in
`00-03`: animation 17 for 27 frames, 19 for 28, 10 for 6, 38.3 px back). VERIFIED by the check `soma-knock`, which
measures Aria's own Soma in the same run (a hit in mid-air and one on the ground in `00-03`) and then the station in
Sector 1 room 21: every sideways speed of the flight, the first 8 vertical speeds, the animations and their lengths
(17 for 22 frames from the lower test height, then 19 for 28 and 10 for 6) and the 0.1875 px slowing on landing equal
Aria's; on the ground the steps after the hit are 1.5, 1.0, 0.5, 0 px in both. A hit from behind gives 16, then 19 for
28 and 10 for 6, and pushes him forwards. With the build define `SOMA_MUT_AIR_FLINCH` (the old flinch everywhere) the
check fails on the ground, the flight and the hit from behind (run). Screenshots looked at: thrown back in mid-air
(`build/test/soma-knock/S-F-09.png`) and the landing crouch beside room 21's hatch (`S-B-31.png`).

Not done: from the apex on the flight uses the station's own fall, which is faster at the top than Aria's (an older
fault, `m3-heroes.md` section 5): the vertical speeds differ from the 9th air frame. A projectile, skeleton, merman,
armoured enemy, a hit from behind on the ground and a hit during a slide or back-dash were not measured in Aria.

## 1. MARS's "Warp to start?" goes to Sector 1's elevator room 1/41

The lead's decision: "Warp to Sector 1's lift room".

**How MARS chooses the place.** MARS's warp writes MARS's start location into the save copy in EWRAM and loads it
(`m1-mars-base.md` 5.5). The start location is seed data: MARS's patcher writes `starting_location` (area, room, a
door of the room, x = `block_x` * 64 + 31, y = `block_y` * 64 + 63, unless the room has a save pad) into the base
patch's reserved start-location record (`ref/mars-patcher-py`, `mf/starting.py`; read, nothing copied).

**The change, data only.** `seeds/demo-open.json` now passes `"starting_location": {"area": 1, "room": 41,
"block_x": 9, "block_y": 15}` to MARS's patcher (through `tools/mars_seed.py`, unchanged). That is x 607, y 1023: on
the elevator platform, one sub-pixel from where Samus's demo start ends its ride (608, 1023). Standing there either
hero can ride UP into the castle or walk RIGHT off the platform towards the save room. No patch, no code.
- The seeded Fusion ROM differs from the old one in 6 bytes, all in that record (MARS address 0x080864C8: area,
  room, x, y; the door byte is the same). VERIFIED by building both seeds and comparing.
- `layout.json` `fusion_bases.mars-demo.patch.result_sha1` is now `1526a62ffd2d95b8627222c9d135af6ed5ef6282`.
- `make demo-mars`: SHA-1 `02be86f7331ccfa1d43939a7d3be7242c752c6bc` (was 80dc0d36...). The vanilla demo is not
  touched (no seed, no MARS) and **has no warp**: its pause screen is Fusion's own.

**Checked** (`tools/spikes/station/warp.py`, the tracer, on `build/demo-mars/combined.gba`, a blank chip, every
frame judged by `adventure_play`'s rules, the chip's stores classified):
- Samus: New, the ride into 1/41 ends at (608, 1023) as before; off the platform to the floor (x 902), energy poked
  to 55; START, L, LEFT, A. One fade, then 1/41 at (607, 1023) in the facing pose, energy 99 (MARS reloads the last
  record, as before). Then the demo's own route: the save pad of 1/1 and a save, back to the platform, UP: the
  crossing into the castle's 00-04 (31 black frames). No rule broken, no store unowned. VERIFIED.
- Soma: New, the castle route to 00-04 and the ride down into 1/41 (608, 1023); off to the floor, HP poked to 155;
  the warp: 1/41 at (607, 1023), standing (pose 0), Soma still Soma with HP 155 (as before: MARS's reload does not
  touch his HP). Then the same route as Samus's: the save pad of 1/1 and a save, back to the platform, UP into 00-04
  (30 black frames). No rule broken, no store unowned. VERIFIED.
- Screenshots looked at (`build/station/warp/`): `soma-4-landed` (Soma standing on the elevator platform in 1/41,
  HUD HP 155, MP 80), `samus-4-landed` (Samus facing the screen on the same platform, ENERGY 99, 10 and 10),
  `soma-6-castle` (Soma at the left edge of the castle's 00-04, HP 155).
- New as each hero starts where it did: Samus's ride ends at (608, 1023) in 1/41 (above); Soma's New starts in the
  castle and is not Fusion's business. `heroes-mars` PASS (its image SHA-1 is the `make demo-mars` one above) and
  `mars-open` PASS on the new seed; `make guards` all ok. The whole suite was not run by this piece.

Found on the way, not repaired: Soma who walks into the save room 1/1 and straight back LEFT, swinging, against its
closed left hatch ended at x 24, y -1 (above the room's top), out of sight, in one run. Not looked into further.

## What the play guide should say

- MARS demo, pause screen, L, "Warp to start?", Yes: the hero in play (Samus or Soma) stands on the elevator platform
  of Sector 1's room 1/41, as after the demo's start. UP rides into the castle; RIGHT leads to the save room 1/1.
  Samus's energy is that of her last station record; Soma keeps the HP he had.
- The vanilla demo has no warp.

## Not done (left for the next piece)

- Item 2: **built 2026-11-12** (above); a projectile, skeleton, merman and armoured enemy not measured.
- Item 3: Soma's double jump from his record (Malphas is ability soul 2: its count is the low nibble of
  `abilitySoulInventory[1]`, 0x02013393, and it is switched on by bit 2 of 0x02013396, cvaos `ewram.h` and
  `sub_08032AB8`; in his record these are player block +0x137 and +0x13A). The station already has a double jump
  behind `SOMA_ABIL` bit 2 (`soma.c`), never set. Aria's own double jump was not measured.
- Item 4: navigation pads (not started). Item 5: UP+B with no red soul (not started). Item 6 (not started).
- A check for the warp under `tools/emu_checks/` (the spike above is the evidence; a mutation would put the plain
  `mars` base's start-location bytes back).
