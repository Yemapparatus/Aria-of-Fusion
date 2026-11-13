# Samus breaks Aria's breakable walls (2026-11-13)

Piece 4 of the lead's queue, the item "Samus can't break hidden walls in the castle" (the second play report,
`00-lead-directives.md`). Built on `m1/crossing-prototype`; MARS demo image of this tree. VERIFIED unless marked.

## 1. What a breakable wall is, and how Aria breaks one

Read from the vanilla ROM (`tools/spikes/samus-walls/find_walls.py`, `break_probe.py`), with DSVEdit's AoS ROM Map
for the two tables:

- A breakable wall is a room entity of type 2 (special object) with id **8**; its update is **cvaos 0x0805008C**
  (the only special object whose update is that routine). Its `+0x30` indexes the list of 18 walls at
  **0x08526064** (0xC bytes each: visual, palette, frame, then width and height in pixels at +6 and +7; the wall of
  00-35 is 32 x 64 px), and its `+0x32` is the wall's number for the flag bit.
- A wall's solidity is not in the room's collision layer: it stamps boxes into the **box bitmap 0x0200F0C0**, which
  Aria's own cell lookup (`sub_08001A00`) folds into every answer. That is why the way opens when the boxes go.
- Its update (read in full): if `+0x0A` is 0 it asks `sub_080421AC` for overlaps with Soma's weapon entity and his
  soul projectiles (the same test a candle uses, which her weapons cannot go through: `m5-samus-castle.md` 4). On a
  hit it makes a debris entity, then, while its HP is not 0, **plays sound 0xD3 and takes one HP** (a wall has
  **HP 3**, so the **fourth** hit is the one that breaks it). A hit at zero HP runs its break: `0x0804FA88(wall, 0)`
  (the breaking effect), **sound 0xAB**, `0x0804FE20(wall)` (which reads the
  wall's entry in the list above and clears the boxes it stamped), sets the broken-wall bit (the block at
  `*0x084F0B14 + 0x344`, bit `+0x32`), marks its square on the map (`0x08012154` / `0x08012048`), and sets
  `+0x59` bit 3, on which Aria's own code removes the entity.
- Measured with Aria's own Soma at the wall of **00-35**: HP 3 -> 2 -> 1 -> 0, the next swing breaks it, four bytes
  of the box bitmap stop being solid, the broken-wall word goes 0 -> 1, the slot empties.

## 2. What she does now

`src/samus/candles.c` (the file now holds both breakables, in one pass: `sm_breakables`, called from her update where
`sm_candles` was. A pass of its own for the walls cost about 2 % of the frame while she fires, measured by
`samus-speed-mars-demo`; one walk of the 46 slots dispatches on each entity's update routine):

- The same reach test as the candles, factored out: her shots and effects by their point (a bomb only on the frame it
  goes off, bomb and flare 16 px each way), the power bomb's blast box, and her body in a damaging pose. The wall's
  box is its own hitbox entry (Aria's table at 0x03001A58, index `+0x73`): measured -16, -32, 32 x 64 px for 00-35's
  wall, which is the wall list's own size.
- A reaching weapon takes **one HP with sound 0xD3**, as Soma's hit does, and a weapon that reaches it at zero HP
  runs the same break path with Aria's own routines, in the update's own order, leaving the entity to Aria's own
  removal. So she needs the same four hits he does.
- The early-out of the slowdown work is kept: when nothing of hers is alive, the slots are not walked at all.
- Test switch `0x0203F7A0` bit 1 leaves walls alone; `+0x0A` records the weapon of the last break, `+0x0C` the walls
  broken, `+0x0E` the hits (the block ends at +0x0F; life.c's own starts at 0x0203F7B0).
- Not done: the per-hit debris entity Aria's update makes (cosmetic; it would need Aria's entity allocator).

Measured: she breaks 00-35's wall with **four beam shots** (HP 3 -> 2 -> 1 -> 0, then the break), clearing the same
bitmap bytes and setting the same broken-wall bit as Soma, and then walks through the opening.

## 3. The check

`samus-walls-mars-demo` (`tools/emu_checks/samus_walls.py`), two tracer sessions at 00-35's wall: Aria's own Soma,
then Samus. Judged: his hits take the wall's HP 3 -> 2 -> 1 -> 0 and the next breaks it (the
yardstick, with its bit set); hers take the same steps in the same number of hits, the bytes that stop being solid are
among his, the broken-wall word ends the same, nothing is
stamped into the bitmap, and the unit counted one wall broken by a weapon of hers. The bitmap comparison is a subset,
not an equality: it is stamped per screen region as the camera moves, and he has to walk to the wall while she shoots
from where she stands.

Mutation `SAMUS_WALLS_MUTATE=none` (the test switch above): 4 judgments fail (her shots do nothing in 240 frames).

## 4. Not covered

- Only 00-35's wall is measured. The other 17 walls differ in size and in which visual they use; the box comes from
  each wall's own hitbox entry, so they should follow (INFERRED, not run).
- Ceilings and floors that break (the same object with a wide, short entry) are not tried, nor a wall broken while
  she is in the morph ball or under water.
- Whether her shots should be stopped by a wall before it breaks is untouched: her beam passes through it as Soma's
  thrown souls do.
- Soul canisters (the lead's third report, "Samus still can't break canisters") are a different entity and are not
  this piece.
