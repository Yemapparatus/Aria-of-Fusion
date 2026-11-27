# The ship in the Floating Garden (lane X2, 2026-11-26)

The lead (`00-lead-directives.md`, "the ship's landing before Julius"): "The ship comes down, lands, lowers the hero,
and then remains there as a Save/recharge room, functioning the same way it did on the Station". The study before it:
`m14-ship-garden-study.md` (option S1, with the ship staying).

## 1. What is built

- **Where:** 05-07, the Floating Garden's room before Julius, where the flight after the Omega arrives
  (`crossings/aria.json` `ship-landing`). Every image with `AOF_SHIP_DEPART`, the save layer and the hero units.
  `src/aria/ship.c` runs from the HP display's draw hook (`doppel.s` `aria_dg_hud_hook`), once a frame, both heroes.
  No new patch site.
- **The landing** (only when the landing's arrival comes in and the ship has not yet landed):
  1. The ship comes down from above the screen to the floor (72 frames, slowing).
  2. Its beam goes down from the hull to the floor (24 frames). The hero is held throughout and kept out of sight by a
     window (WIN0: the OBJ layer off around him, below the hull). He shows from the top down as the beam passes him.
     One rule for both heroes, whoever draws them.
  3. The landing's own question follows, as before (`swap.c` `aria_landing_frame` waits while `aria_ship_busy`):
     Stay saves there, Swap brings the other hero in.
- **The ship stays.** In 05-07 it is drawn standing whenever it has landed. Walking under its hatch from outside
  touches it: both heroes are refilled (`crossing.c` `aria_ship_refill`: Soma's HP and MP to their maxima, Samus as a
  statue heals her, and the other hero's record through `aria_heal_other`), and the landing's question is asked
  again. Stay is the kernel's commit (`aria_landing_commit`, which now also refills the other hero); Swap is
  `aria_landing_swap`. No flight is offered (the lead's Reading). It adds no exit, so `goal-seal`'s room stays sealed.
- **The picture.** Fusion's gunship at rest, its cockpit over its body, at half size (96 x 52; the full ship, 192 x
  104, does not fit beside the lift and the pillar in a one-screen room). It is composed at run time from the image's
  own Fusion half: graphics 0x082F159C, palette 0x082F459C, frames 0x082F465C (body), 0x082F46B2 (cockpit) and
  0x082F46CC (beam); vanilla Fusion addresses, the same on the MARS bases (VERIFIED by reading both ROMs). Nothing of
  the ROM is in the code or the web bundle.
  - The cockpit's glass (Fusion's palette row 8) is a 32 x 32 layer over the body (row 9), so every pixel keeps its
    own colour. Four OAM entries: the glass, the body's 64 x 64 and 32 x 64, and the beam's 16 x 8. Entries 124-127 of
    Aria's shadow OAM, OBJ priority 1.
  - It is composed again only when its tiles were overwritten (a signature of two tile words). Its two palette rows are
    written every frame into Aria's base copy (EWRAM 0x02011DDC, from which Aria makes the frame's rows, faded with the
    room), the made copy (0x020121DC) and the hardware.
  - Measured: rows written only to the made copy were black above the line the hook runs at. Composing takes about
    four frames, once per entry into the room.

## 2. Resources (granted, R2-ram.md, 2026-11-26)

| What | Use |
|---|---|
| Aria EWRAM 0x0203F2A8-0x0203F2B7 (`aria_ship_state`) | +0 the landed mark, +2 phase, +3 timer, +4 flags, +5 the frame's key, +6 the ship's feet (screen y), +8 compositions, +A touches, +C the tiles' signature. Zeroed by every Aria boot. |
| OBJ slots 8-9 (tiles 0x200-0x20F and 0x280-0x28F with the rows below) | marked in use in Aria's slot table (0x02012FF0) only while the ship is drawn in 05-07, and freed when the room changes. (Slots 10-11, kept for Hammer until batch 15, are released: Aria puts his graphics in 6-7, section 7.) |
| OBJ palette rows 12 (glass, beam) and 13 (body) | in 05-07 while the ship is drawn; the 26 colours need both rows. Row 11 is Hammer's (Aria's own allocation, section 7). |
| The world row's bit 4 (0x10, `KERNEL_WORLD_LANDED` in `kernel.h`; granted 2026-11-26), "the ship has landed in the castle" | Set when the ship has lowered the hero (with "flown", bit 2, if it is not set yet), through `kernel_world_set`; read through `kernel_world_flags`. Every Aria boot (a swap's re-entry, a death's restore, a Continue) zeroes the RAM mark, and GF's "flown" is set at the flight, before the landing, so only this bit tells a re-entry from the first landing and keeps the ship after a reload. Without a world row (an image without `--one-pool`) only the RAM mark keeps it, for one boot. GF's `goal-flight` now expects 30 (0x1E) committed after the landing's Stay, with the coordinating session's OK. |

Measured before the request (VERIFIED, `tools/spikes/x2-neighbour-ends/landing_obj.py`, after a landing, walking and
attacking): with Soma, slots 0-5, 14 and 15 are in use; with Samus, 0-5 and 12-15. Rows 0, 1, 4 and 6-10 are used by
Soma, and Samus also uses 2, 3, 5, 14 and 15.

## 3. Checks (`tools/emu_checks/ship_garden.py`, all VERIFIED PASS for both heroes)

One session each. The image is the Samus playtest mode's on the MARS base, one pool (a seed's image: its save has the
world row), with New for either hero starting at the landing's arrival.

| Check | What | Mutation (each run and failing) |
|---|---|---|
| `ship-garden-land-HERO` | The ship comes down to the floor (69-70 frames) and lowers him (24). It is drawn every frame from its first composition. The hero is inside the window on every frame until the beam reaches him. Then he stands at x 160, the window is off, and he is asked. Its 102 tiles equal `tools/ship_gfx.py`'s composition of the Fusion ROM word for word, and its two rows equal Fusion's palette. | `nodraw` (not drawn: fails "drawn"); `nolower` (no window: fails "hidden") |
| `ship-garden-save-HERO` | Stay at the landing saves (1). A touch asks again, and Stay saves again (2). His death brings him back to the ship (05-07, x 160), with the ship standing (drawn on all 90 frames looked at, no landing again) and nothing asked. Then a soft reset and Continue find him there again, the ship standing and nothing asked, with the RAM mark 0 (the save's bit 4 keeps it). | `nocommit` (`ARIA_MUT_LANDING_NO_COMMIT`: 0 saves); `nobit` (`ARIA_MUT_SHIP_NO_BIT`, the RAM mark only: no ship after the death or the Continue) |
| `ship-garden-refill-HERO` | Hurt to 20 (Soma's HP, Samus's energy); the touch gives back the maximum, before the question. | `norefill` (`ARIA_MUT_SHIP_NO_REFILL`: still 20) |
| `ship-garden-swap-HERO` | Touch, Swap: the other hero is in play in 05-07, the ship standing (it never comes down again: the re-entry is a fresh Aria boot, so the bit keeps it), the new hero asked, nothing saved (1). | `forget` (`ARIA_MUT_SHIP_FORGET`: the ship comes down again); `nobit` (the same) |

Not checked: that the other hero's record is refilled. `aria_heal_other` is the statues' own (lane SW's check), and
here the other hero's record is full from New.

## 4. The allocator with slots 8-9 held (the coordinating session's test; VERIFIED, `ship_stress.py`)

In 05-07 after the landing, compared at each step with the ship's tiles before it:

- **Soma.** The Imp (a familiar) took slot 14 and Death's Sickle slot 13, both drawn. The Giant Bat flew off-screen
  as itself. After Legion (UP+B), 70 entries were shown at 15 frames and 66 after.
- **Without the slots marked** (`ARIA_TEST_SHIP_NO_CLAIM`), every step gave the same slots and the same numbers: the
  claim changes nothing for these. Whether UP+B cast Legion there was not confirmed from the screenshots.
- **Samus.** Charge shots and missiles stay in her own windows (slots 12-14): the slot table did not change, and
  76 entries were shown.
- In every step of both runs, the ship's 128 tiles were unchanged, no other entry used them, and the ship was drawn.

## 5. Limits

- Composing takes about four frames, once per entry into the room (and after anything else writes its tiles).
- Without the world bit (images without `--one-pool`, such as the plain playtest image), a death or a swap's re-entry
  forgets that the ship landed. A re-entry then sees the ship come down again, and after a death there is no ship until
  the next landing.
- The window that hides the hero during the landing also hides the ship's pixels inside it (20 px wide, below the
  hull) for those 1.6 s.
- Hammer stands in 05-07 since batch 15 (section 7).

## 6. Runs (2026-11-26, this branch)

- `make test-unit`: 461 tests OK (one expected failure).
- The eight `ship-garden-*` checks: PASS. Their six mutations, each on both heroes: every one FAILS at its own step
  (`nobit`: save at the death and at the Continue, swap at its re-entry).
- Other lanes' checks that pass through 05-07 or the landing: `ship-landing`, `goal-seal-mars-demo`,
  `goal-julius-mars-demo` (Julius's room still loads after 05-07) and `goal-finale-statue-mars-demo` PASS;
  `goal-flight` (expecting 30 after Stay) PASS; its mutations `noflown` and `nostation` still FAIL.

## 7. Hammer in 05-07 (batch 15)

The lead (2026-11-26): "Yes, with his normal endgame shop option". The coordinating session's Reading: Hammer stands
in 05-07 with his own lines and the endgame stock, whatever the story flags say when the player arrives. Granted
2026-11-26 (R2-ram.md).

- **What he is** (VERIFIED from the ROM and cvaos, and in play): Aria's special object 0x20 with scene 26. 00-00's
  record is at 0x08510A20. `Object20Create` (0x0805B42C) calls scene 26's create (0x08065CD8), which deletes him
  unless event flags 0x20 (a game's start) and 0x2E (met in 02-05, set by scene 25) are set. It loads his graphics
  itself (NPC set 3) through Aria's allocator. His talk is `sub_08065DB8`; his shop is the menu state 9
  (`sub_0805AF68`).
- **Made in 05-07** (`ship.c` `hammer()`): once a visit while the ship stands, by Aria's own record routine
  (`sub_0800F1FC`) on a record of our own: x 64, y 175, spawn index 2, type 2, object 0x20, scene 26.
  - Flags 0x20 and 0x2E are set only for that one call, and only those that were clear; they are put back at once
    (VERIFIED: 0x2E clear after it).
  - He stands on the ramp left of the ship, his feet at its height, clear of the ship (from x 112), the lift's column
    (x 96-128), the pillar and the barrier at Julius's door (which pushes back from x 36).
  - His graphics land in Aria's slots 6-7 (tiles 0x110-0x11F and 0x190-0x19F with the rows below), with palette row 11:
    Aria's own allocation, measured with both heroes.
- **His stock** (patch `hammer-shop-pool`, `src/aria/hammer.s`): the shop's setup `sub_08067310` chooses its pool
  from the halfword at gEwramData+0x37E (bit 0x10 pool 1, bit 0x02 pool 2: event flags 0x214 and 0x211). An 8-byte
  long jump at 0x080673C8 through r3 (guard 42 bytes, `make guards` ok) redoes the displaced loads. In 05-07 it chooses
  pool 2, the endgame list at 0x08526C40 (38 items; pools 0 and 1 have 18 and 31); everywhere else it resumes at the
  vanilla tests. No flag is set.
  - Measured: the pool is chosen when BUY is chosen, not when the shop opens.
- **Samus at his shop:** vanilla behaviour. The shop opens for her; purchases are Soma's, paid from his gold, into his
  inventory (the coordinating session's choice; the lead may want a refusal). VERIFIED: she comes back into play
  drawn, with the ship drawn.
- **Checks** (`tools/emu_checks/hammer_garden.py`; mutations `HAMMER_GARDEN_MUTATE`):

| Check | What | Mutation (each run and failing) |
|---|---|---|
| `hammer-garden-HERO` | D: drawn at x 64, his OAM in row 11, slots 6-7, flag 0x2E clear after. T: UP beside him begins his talk (the scene's state 1 to 2). S: his shop opens with pool 2. B (Soma): the first item bought (gold 50000 to 49900, one item added). After: back in play in 05-07 beside the drawn ship. | `nohammer` (not made: D, and the rest is not reached); `nopool` (the vanilla choice in 05-07: S); `poor` (Soma's gold 0, the check's own: B) |
| `hammer-pool` | A fresh game (New as Soma at 00-00's right door), flag 0x2E poked, 00-00 entered again: his shop there opens with pool 0, as vanilla. | `anypool` (`ARIA_MUT_HAMMER_POOL_ANY`, pool 2 in every room) |

Runs (2026-11-26): the three Hammer checks PASS and each mutation FAILS where it should. The eight `ship-garden-*`
checks, `goal-seal-mars-demo` and `goal-julius-mars-demo` PASS. `make guards`: 407 ok, `hammer-shop-pool` among them.
`make test-unit`: 475 OK (one expected failure).
