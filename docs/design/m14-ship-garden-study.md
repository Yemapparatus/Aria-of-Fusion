# The ship's drop-off in the Floating Garden, and Hammer there (study, batch 14)

The lead (2026-11-26, `00-lead-directives.md`): "see what your options are for having Samus's ship literally drop the
player off in the Garden room pre-Julius. Also look to see if it's possible to place Hammer there with his shop and
custom dialogue." A study only: nothing is built. The lead chooses an option first.

## 1. What is there today

- **The ship already lands in the room before Julius**, without being seen. After the Omega, the flight hands over
  to `ship-landing` (`crossings/aria.json`; `layout.json` `ship.landing_arrival`): the Floating Garden's **05-07**,
  the room before Julius's 05-06, entered with the crossing's fade. The hero stands at room x 160 on the floor, facing
  Julius's door, and the castle asks "Swap characters?" and saves (`"commit": 1`). In a goal image, 05-07's ceiling
  and 05-05's hole above it are closed, so only this landing reaches the room and nothing leads back (VERIFIED by
  reading the record and `m14-goal-castle.md` 4.3; that lane measured the values).
- **05-07 holds two entities** (VERIFIED, read from the ROM: room header 0x08517790, entity list 0x08518044):
  special object 0x06 at (8, 160), the barrier at Julius's door; and special object 0x29 at (112, 80), var 166, the
  lift. One screen wide.
- **Hammer's shop is a scene of Aria's story object.** VERIFIED by reading the ROM (by script) and `ref/cvaos`'s
  assembly, which builds the same ROM:
  - The castle's first room 00-00 holds an entity record at 0x08510A20: type 2 (special object), object 0x20, var 26,
    at (277, 704). Next to it are scenes 27 (x 138), 28 (x 106) and 3 (x 120).
  - `Object20Update` (0x0805B510) calls the routine for each scene through a table at 0x085266D8, indexed by the
    entity's +0x30. Entry 26 (0x08526740) is `sub_08065DB8`.
  - `sub_08065DB8` is Hammer's talk. It waits for the player within a box (`sub_08068AD4`, size 0x40) and a new key
    in mask 0x42. It picks a conversation number into +0x14 (0x2D, or 0x2C) by event flags (`sub_08012078` with 0x32
    and 0x26), and sets flags with `sub_08012048`. Then `sub_0805AF68` opens the shop: it stores 9 in the in-game
    menu state (EWRAM 0x02000064, the byte our checks call A_MENU) and writes 0xFF to a display register
    (`gDisplayRegisters` +0x48).
  - Menu state 9 runs `sub_0805AFC0`, whose setup `sub_08067310` chooses the stock: pool 0, 1 or 2 by bits 0x10 and
    0x02 of the event halfword at EWRAM 0x0200037E. This matches research report 03 (pools 0x08526C04, 0x08526C1C,
    0x08526C40).
- **What draws Hammer's sprite is not yet known** (ASSUMED: scene 26's own helpers `sub_08067898`, `sub_08067934`
  and `sub_08067A04`, which scene 28 also calls, or scenes 27 and 28 in 00-00, or the room's graphics). This is the
  first thing to prove for every Hammer option below.
- **Custom castle text has a path already.** Lane GA's `goal-text` hook (0x08041462, the tail of Aria's string lookup)
  serves chosen string entries from GA's seed table: the books' descriptions and Arikado's message (VERIFIED by
  reading `m14-goal-castle.md` 3.1 and 3.2). Which string entries Hammer's conversation numbers 0x2C and 0x2D become
  is not read yet (ASSUMED: through the same lookup).

## 2. Options for the ship

| | S0: as built | S1: the ship seen, it lowers the hero | S2: the ship seen, standing |
|---|---|---|---|
| What the player sees | the fade, then the hero in 05-07 | the ship comes down from above in 05-07, hovers, lowers the hero to the floor (as Fusion's own ship lowers Samus at the docking bay), and rises out of the room; then the swap prompt | after the fade the ship stands at the top of the room above the hero, for the swap prompt, then leaves |
| Changes | none | the landing's hold (`src/aria/swap.c` `aria_landing_frame`, which already runs every frame of it) plays a short scene: OAM entries for the ship, moved frame by frame; the hero's arrival held off-screen above, then lowered; the record keeps its values | the same, without the movement |
| Data | none | the ship's tiles and palette, copied at build time from the image's own Fusion half into Aria's OBJ VRAM (no ROM byte in a committed file); where Fusion keeps them is not read yet (ASSUMED: a few dozen 8x8 tiles) | the same |
| RAM, sites, OBJ | none | about 16 bytes of RAM for the scene (to ask for: R2-ram.md); no new patch site (INFERRED: the hold's hook is enough); OBJ tiles and one palette row free in 05-07 during the landing (to measure: the barrier, the lift and the hero's own) | the same, less RAM |
| Risks | none | the ship's size against a one-screen room; OBJ space in 05-07; Samus's and Soma's poses while lowered (both heroes land there); the swap prompt's timing after the scene | the same, fewer |
| Checks | `ship-landing` as now | `ship-landing` extended: the ship's OAM frame by frame, its tiles the Fusion half's own, the hero placed after; mutation: no ship drawn | as S1, without the movement |
| Cost | 0 | about 1.5 aw | about 1 aw |

## 3. Options for Hammer

| | H1: Hammer and his shop in 05-07, his own words | H2: H1 with new lines | H3: a scene of our own |
|---|---|---|---|
| Changes | a room edit: 05-07's entity list (two records) gets a third, a copy of 00-00's scene-26 record placed on 05-07's floor clear of the lift (x 112) and the landing (x 160). Written at build time into free space; the header's list pointer (+0x14) changes, as a guarded word patch | as H1, and his conversation in 05-07 shows new strings: through GA's `goal-text` hook (its list of served entries grows), from a table in the seed region (a range to ask for) | as H2, with a new scene number and our own talk routine in place of `sub_08065DB8` (a new table entry), calling the same shop opener |
| Shop | vanilla: menu state 9, the stock by the event bits at 0x0200037E (likely the last pool by then: INFERRED, since the flags are late-game ones) | the same | the same, or a stock of our own |
| RAM, sites, OBJ | none if he draws as in 00-00; OBJ tiles and a palette row for his sprite in 05-07 (to measure) | as H1; a seed-region range for the text | as H2, and a code region |
| Risks | his sprite may not load in 05-07 (the open question of section 1); his talk is gated by story flags (0x32, 0x26) that may stand differently after the Omega; the shop is paid in gold, Soma's, while Samus may land (the swap prompt comes first, so Soma can be chosen); his box overlapping the barrier at Julius's door | as H1; if the hook serves his entries everywhere, 00-00's Hammer would say the new lines too (so: only in 05-07) | the most code |
| Checks | a landing session: Hammer drawn in 05-07, UP opens the shop (menu state 9), the pool the flags give; mutation: the record left out | as H1, and the text shown; mutation: the vanilla text | as H2 |
| Cost | about 1 aw (half of it proving his sprite) | about 1.5 aw | about 2 aw |

## 4. Summary

- The ship already sets the player down in 05-07 (S0); "literally" would be S1, the ship seen lowering the hero, for
  about 1.5 aw.
- Hammer can stand there with his own shop through a data edit of 05-07 (H1, about 1 aw), if his sprite loads there.
  That is unproven and is the first step of any Hammer option. New lines (H2) reuse lane GA's text hook (+0.5 aw).
- S1 and H2 together come to about 3 aw. Nothing is built until the lead chooses.
- Every Hammer option needs the coordinating session's grant (R2-ram.md) for the list's free space and its guarded
  word. S1 and H2 also need RAM or a seed-region range.
