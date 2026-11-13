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
- Whether her shots are stopped by a wall before it breaks: section 5 (they are, unless the Wave beam is equipped,
  and either way the shot takes one of its HP).
- Soul canisters (the lead's third report, "Samus still can't break canisters") are a different entity and were not
  this piece; section 6 does them. Looked for, 2026-11-13: Aria's **candles are entity type 3**, and both subtypes in the castle corridor
  (0, 44 of them; 1, three) run the **same** update, cvaos 0x08045EE0, which `candles.c` already breaks (VERIFIED:
  00-03 holds one of each, slots 0x1F-0x21, all three on that routine). So neither the canisters nor the "larger
  candle types in Top Floor" of the lead's third report are candles: they are other objects, and which room the lead
  saw them in would say which. The castle corridor's own special objects are ids 0, 2, 7, 8 (the breakable wall), 10,
  14, 15, 18, 28, 29, 31 and 32 (their update routines are in the list at 0x084F0ED8). **Answered** on 2026-11-13 by
  the lead, and built: the canister is a pickup and the larger candles are objects 14 and 15 (section 6).

## 5. Her shots and Aria's terrain: Wave through, the rest stop, the hit still counting (2026-11-13)

The lead, on being told her shots fly through the castle's walls: "Samus's full kit includes Wave beam which is
supposed to pass through walls however if wave beam is not equipped, shots should collide with walls and stop. I think
these collisions should still contribute to breaking walls though." (`00-lead-directives.md`.) Then, having played the
images of 56ec8b7: "From what I can tell, the beam behavior regarding walls seems to be correct now. Wave beam passes
through, but contacts the wall when disabled".

**What was wrong.** Her body's collision reaches Aria's cells through two gated routines (`ClipdataProcessForSamus`
0x08068B1C and `SamusCheckCollisionAtPosition` 0x0800A4E0), but her **projectiles** ask a third one,
`ClipdataProcess` (mf clipdata.c, vanilla **0x08068BC0**, reached from `ProjectileCheckVerticalCollisionAtPosition`
and `ProjectileCheckHittingSolid`), which was not gated: inside her swap it read Fusion's own clipdata, which this
image leaves empty, so every shot of hers saw air everywhere. VERIFIED: a beam fired left in 00-35 left the room
through its wall (room x -62).

**The gate was the whole fix** (`samus-fusion-clipproc`, `hook.s sm_clipproc_gate`): it answers `ClipdataProcess`
from the same bridge inside her swap, with the same argument order. The lead's play says so, and the measurement
agrees once it is made properly (`tools/spikes/samus-walls/wave.py`, in 00-35 with the wall's HP poked high so it
cannot break, each shot's own life recorded by its slot):

| | where her beams ended (room x; the wall's box is 0 to 32, she fires left from x 60) |
|---|---|
| Wave equipped (her demo kit, beamStatus 0x1F) | -53 to -63, out of the room: they pass through, as Fusion's Wave beam does |
| Wave cleared (0x17) | 20 to 24, the wall's own face: they stop |

**The claim of 2026-11-13 that they did not stop was wrong, and the mistake is worth keeping.** That measurement
reported the left-most point *any* live projectile reached over a phase, and the Wave phase ran first: the shots it
saw past the wall were Wave shots still in flight when the phase changed. A per-shot record (each slot's run with one
type, where it appeared and where it was last seen) shows the two cases apart at once. One number over a whole phase
hid a difference that per-shot numbers make obvious.

**What was really missing: the second half of the rule.** A shot that stops at a wall dies in the frame it arrives,
and the breakable pass runs once a frame, after Fusion's projectile update: measured, her shots were inside 00-35's
wall's box on **4 frames of 60** while she fired at it, and the wall lost 2 HP in 120 frames and never broke
(2026-11-13, with Wave cleared). So the collisions were not contributing to breaking the wall.

A wall now counts its sources instead of asking "what reaches me this frame": `sources_reaching` returns a bit for
each of her 16 projectile slots, the power bomb's blast and her body, with **10 px of margin** on a shot's point
(`WALL_MARGIN`: one frame of her beam's flight, measured at about 6 px), and the wall takes one HP for the sources
that are new since the last frame, at most one hit a frame. A source keeps its bit while it keeps reaching the wall
and loses it when it stops, so a slot reused by the next shot counts again. Measured with Wave cleared: her shots
stop at the wall (no beam of hers reaches past room x 26 while it is solid) **and** break it in the same four hits as
Soma's swings.

**The check.** `samus-walls-mars-demo` has a third session W: the same room with `gEquipment.beamStatus` bit 3
cleared, judging that the wall takes the same HP steps as Soma's and that no beam of hers passes its box while it is
solid. Mutations: `none` fails 6 judgments, `burst` (a hit a frame) fails the spacing.

**Still not covered.** Only a breakable wall was measured; whether her shots stop at every kind of Aria terrain
(slopes, thin floors, the one-way platforms) is not measured, and neither is what a stopped **missile** or charged
shot does. Nothing was done about her shots in the station's terrain, which is Fusion's own.

## 6. The castle's other breakables: soul canisters, wall torches, large candles (2026-11-13)

The lead's third report ("Samus still can't break canisters", "Samus still couldn't break some larger candle types in
Top Floor") with the rooms they named when asked: "there's always a grey soul canister for Gravekeeper located in the
merman room with the water" and "a bunch of large 'objects' that are breakable and act as candles in the first bottom
room of Top Floor" (`00-lead-directives.md`). Then, on testing: "Flames in merman room by canister still not
breakable". VERIFIED unless marked.

**What each of them is** (read from the vanilla ROM: `tools/spikes/samus-walls/room_list.py` for a room's entity
list, `find_walls.py` for the census, `canister_probe.py` for Aria's own hero breaking each one):

| | what it is | its update | where its drop comes from | the castle has |
|---|---|---|---|---|
| Soul canister | room entity **type 4** (a pickup), subtype 8 | cvaos **0x08044840** | the soul it holds: `0x0804459C(x, y, +0x36, +0x32, 0)` | the one of 00-05 and one of 09-06 among others |
| Wall torch | special object **15** | **0x08050E3C** | the candle drop routine `0x08045F9C`, kind from its +0x30 (low byte), value from its +0x32, no y offset | **357** in **74** rooms |
| Large candle | special object **14** | **0x08050CC0** | the same routine, kind and value from the table at 0x08526370 by its +0x32, y offset -20, and the pieces it breaks into (0x08050A3C) | **374** in **144** rooms |
| (Candle) | room entity type **3** | 0x08045EE0 | the same routine | the ones `candles.c` already broke |

So every one of them asks `sub_080421AC` the same question a candle does (the overlap mask **0x1E**), which her
weapons cannot go through, and `candles.c` does what each update does after a hit, with Aria's own routines.

**Why the canister needed a patch and the others did not.** A pickup is not put in the room-entity slots 0x1B-0x48
that the breakable pass walks: Aria allocates it from the **pool of slots 0x49-0xCF** (the range its own allocator
call names), where the canister of 00-05 took slot 0x4B. Walking 135 more slots every frame would cost more than the
whole pass does (`m5-samus-speed.md`), so the canister's **own update is gated** instead
(`patches.json samus-aria-canister`, `hook.s sm_aria_canister_gate`, guard 8 bytes at 0x08044840): the gate calls
`sm_canister_hit`, which breaks it when she is the player and a weapon of hers reaches it, and otherwise re-does the
four displaced instructions and lets Aria's own update run. That costs nothing on the frames no canister is in the
room. Torches and large candles are special objects, so they are two more branches of the one pass.

**What she does now.** One hit breaks a canister (it has no HP), and Aria's own routines make the soul, play sound
0xA2, hide the canister, set its timer and remove the glow it links at +0x18. A torch and a large candle break as a
candle does (drop, sound 0xA2, hidden, the flame's 40 frames), a large candle with its pieces as well. Boxes come
from each entity's own hitbox entry as before (measured: the canister of 00-05 is -8, -32, 16 x 32 px; the large
candles of 09-10 are -8, -48, 16 x 48 px).

**The check.** `samus-breakables-mars-demo` (`tools/emu_checks/samus_breakables.py`), two tracer sessions, Aria's own
Soma then Samus, each in 00-05 (the canister and a torch) and 09-10 (a large candle), each target walked up to and
attacked until it breaks. Judged: Soma breaks all three (the yardstick); she breaks all three; the entities her
breaks leave in Aria's pool are the same kinds his leave (the soul, the drop); and the unit counted them. Measured:
she breaks the canister in 4 frames (Soma 9), the torch in 1 (Soma 21) and a large candle in 12 (Soma 6).
Mutation `SAMUS_BREAKABLES_MUTATE=none` (the defines `SM_MUT_NO_CANISTERS` and `SM_MUT_NO_CANDLES`): 6 judgments
fail, the Soma half still passing.

**Not covered.** The lead's "very large 'triple candle' higher up in Top Floor" was not identified as such: every
special object 14 of the Top Floor now breaks (09-05, 09-06, 09-10 and 09-12 hold them, with three different visuals
between them), so if the triple candle is one of those it is fixed (INFERRED, the one measured is 09-10's); if it is
some other object it is still open, and the room would say which. Nothing else in the castle asks
`sub_08045F9C`: the census above is the whole of it.

## 7. A wall's hits are felt: one hit a shot, and Aria's debris (2026-11-13)

The lead, on the walls: "Breakable walls break now but there's no sound of them cracking or any indication that the
initial hits do anything" (`00-lead-directives.md`).

**What was wrong.** A hit was counted every frame a weapon of hers reached the wall's box, and her beam crosses a
32 px box in about six frames, so a single shot took all four of the wall's HP: three cracking sounds in three
consecutive frames, then the break. Measured on the old code (the check's `burst` mutation, which restores it): the
HP steps fell on frames 13, 14 and 15.

**What it does now.**

- **One hit per source.** The record at EWRAM 0x0203F7D8 holds, for the last wall reached, the sources that have
  already taken one of its HP: a bit for each of her 16 projectile slots, one for the power bomb's blast and one for
  her body. A slot whose shot is gone loses its bit (the live-shot mask the pass takes each frame), so the next shot
  counts again; the blast and the body lose theirs when they stop reaching it. So one shot is one hit, as one swing
  of Soma's is one hit. Measured: frames 13, 18 and 24 with her beam fired every 8 frames, against Soma's 35, 65, 95.
- **Aria's own debris on each hit.** The wall's update loads a graphics descriptor (`0x0803AFB8` with its own pool
  word), takes an entity from the pool (`0x08000DA0(0x49, 0xCF, update)`, the update from its other pool word) and
  gives it the wall's layer, order, position and +0x59 bit 1. Both pool words are read at run time, so no ROM byte is
  written here. Measured: her first hit now puts the same entity kind into Aria's pool as Soma's hit does (the
  `hit_debris` judgment of `samus-walls-mars-demo`).

The cracking sound 0xD3 and the break sound 0xAB were already Aria's own and are unchanged; what the lead could not
hear was three of them inside four frames.

**What the pass costs.** The walk itself is below the measurement's resolution:
`tools/spikes/samus-walls/pass_cost.py` fires her beam in 00-03 for 120 frames with the pass on and off in the same
session and reads 99.17 % of full speed either way; the phase in which the room's candles actually break reads
96.67 %, which is Aria's own drop entities, not the walk. `samus-speed-mars-demo` reads 90.8 % for its beam phase
against the 93.8 % recorded for the IWRAM piece; the check's own note ("80 to 83 %, depending on where the zombies
are") covers that band, and the pass measurement above says the walk is not it (ASSUMED: the rest is where the
zombies stand).
