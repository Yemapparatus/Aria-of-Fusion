# Samus in Aria's water, and the Gravity Suit (2026-11-13)

Piece 4 of the lead's queue (`00-lead-directives.md`, "The order of the next pieces"), the item
"No water collision or gravity suit interactions - Samus should float like Soma without gravity suit, with it she
should sink like Soma does with Skula". Built on `m1/crossing-prototype`; MARS demo image of this tree.
VERIFIED unless marked.

## 1. What Aria's own hero does (the yardstick, measured first)

`tools/spikes/samus-water/soma_water.py`: New as SOMA in the demo (a 100% Soma), then 00-05's pool by Aria's room
request; his room position, speed (16.16 px) and animation read every frame. The pool's collision cells
(`tools/spikes/samus-water/room_cells.py`, read from the ROM the way Aria's own lookup does): water rows y 400-447,
the floor solid from y 448, the pool 288 px wide between walls at x 128 and x 415.

| | Soma, no yellow soul | Soma with Skula (yellow soul 1) |
|---|---|---|
| Walking off the platform into the pool | falls, and in the water his fall is cut to **3.0078 px a frame** on the first frame below the surface, then slows by **0.65625 px a frame each frame** | the same cut, then he keeps sinking (his in-water fall settles near 2.4 px a frame) |
| Where he comes to rest | **y 425.6**, i.e. his feet 25.6 px below the surface and his head about 2.4 px above it | **y 447**, the pool's floor |
| After the dive | sinks **9.6 px** below that rest, then rises at **0.75 px a frame** back to it | no rise |
| Walking, jumping | walks at his walking speed (1.5 px a frame) with his feet at the rest line and jumps out of the water as from the ground | as on land |

So Aria's float is a line a fixed distance under the surface that the body rests on, a sink-and-return when the body
lands on it, and ordinary walking and jumping from it. Skula turns the line off. (The yellow-soul slot 0x0201326B
holds the soul number **plus one**, 0 for none: measured, value 1 is Undine, who walks on the surface, value 2 is
Skula.)

## 2. What she does now

`src/samus/samus.c`: the water's line is added to the collision bridge, so Fusion's own physics do the rest.

- **The line.** Without the Gravity Suit (`gEquipment.suitMiscStatus` bit 5) or the SA-X suit, a point
  `FLOAT_DEPTH` (22 px) above a probe being in water makes that pixel floor-solid, one-way like Aria's thin floors
  (`float_at`, `floor_solid_px`, `clip_at`). Her hitbox is 31 px tall, so 9 px of her stays above the surface, as
  Soma's head does. In the morph ball the depth is `FLOAT_BALL` (6 px), which keeps the same 9 px of the 15 px ball
  above the water.
- **The sink and the return** (`float_before`, `float_after`, state at EWRAM 0x0203F7C0). Landing on the line from a
  fall sinks it under her at her fall speed, capped at Aria's own first in-water speed (3.0078 px a frame, so the
  sink is about the same however far she fell), slowing by 0.65625 px a frame each frame and rising back at
  0.75 px a frame. Measured: she sinks **8.0 px** and is back on the line in 12 frames (Soma: 9.3 px).
- **Deeper than the line** (she unmorphs at the bottom, or arrives under water): the line comes to her feet and
  rises at the same 0.75 px a frame, carrying her up. It is clamped to the water column at her x, one pixel above the
  pool's floor, and it does not follow her while she is in the air; without that clamp the morph ball rode 14 px into
  00-05's floor for a frame (measured).
- **A jump** from the line lets the water go at once, so her jump is her own (measured: 57.75 px from the line, her
  ordinary jump).
- **With the Gravity Suit** (or SA-X's), `WAT_DEPTH` is 0: water is air to her, as before this piece. She sinks to the
  pool's floor and walks, runs and jumps there.
- The bridge's own skipping of whole empty cells is switched off while a line exists, since the line is not a cell.

## 3. The check

`samus-water-mars-demo` (`tools/emu_checks/samus_water.py`), four tracer sessions in 00-05's pool, each under a
minute: Aria's own Soma floating, Soma with Skula, Samus without the Gravity Suit, Samus with it. It judges her
against Aria's hero in the same pool in the same run, not against our own record:

| Judged | Measured |
|---|---|
| Her rest without the suit is within 6 px of floating Soma's | 421.75 against 425.9 (3.85 px) |
| That rest is clear of the floor by more than 15 px | 25 px (Soma with Skula rests at 447) |
| Her rest with the suit is within 2 px of Soma-with-Skula's | 447.75 against 447 |
| Landing sinks her 3 to 14 px and she returns to the line | 8.0 px (Soma 9.3), back in 12 frames |
| She walks at least 20 px with her feet on the water, grounded | 78 px, 60 of 60 frames grounded |
| She jumps at least 40 px above the line and lands back on it | 57.75 px, back at 421.75 |
| She is never below the pool's floor | deepest 429.75 |

The check empties the room's entity slots before each phase (its own poke): 00-05's mermen knock either hero about
and the frames stop being about water.

Mutation `SAMUS_WATER_MUTATE=none` (the unit's test switch 0x0203F7C0 bit 0, water as it was before this piece):
3 judgments fail (she rests on the floor at 447.75, not clear of it, and never sinks or returns).

## 4. What this piece did not do

- **Only the float is Aria's.** Fusion's own underwater physics (`gSamusPhysics.slowed`: two thirds gravity, three
  eighths of the fall cap, half the horizontal acceleration, no Speed Booster) are **not** switched on in Aria's
  water. She walks and jumps at her land speeds on the line. The lead's rule asks for Soma's float, which is what is
  built; whether her movement should also slow under water is an open question for the lead.
- **No splash, no sound, no underwater graphics.** Fusion's water effects come from its own environmental-effect
  code, which our arrival does not feed in Aria.
- **Found, not repaired:** jumping from the water within about 10 px of the left edge of 00-05's one-way platform
  (x about 190) stops her under it, 20 px up instead of 58 (measured; the check jumps where she falls in, at x 153).
  This is the one-way floor's ceiling behaviour in the bridge, not the water, and it needs its own look.
- **Not measured:** water in any other castle room (the Reservoir's larger pools, water with a current, the boat of
  the lead's list), her death under water, a crossing out of water, and water in the morph ball with the Gravity Suit.
