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

His lines in 05-07 are the lead's since lane HD: section 8.

## 8. Hammer's lines in 05-07 are the lead's (lane HD, 2026-11-26)

The lead (`00-lead-directives.md`, 2026-11-26): "I want to write hammer's dialogue in the Garden myself", then his line,
"Hey there! That's a fancy ship ya got there, no wonder yer so popular with the ladies!" ("yer" came a moment later;
then "Hammer's line, punctuation": a period at the end of the first box and a capital "No", 8.3). In
05-07 his lines come from `text/hammer-garden.txt`, which the lead edits. Everywhere else he keeps Aria's. The text is
the same in every image (not per seed). It is compiled into the Aria unit, so it is also in the randomizer's release
bundle and in the web page's images.

### 8.1 His talk, in vanilla terms (VERIFIED by reading `ref/cvaos` code_08060B98.s, code_08039340.s and the ROM; and in play)

- **The talk** (`sub_08065DB8`, scene 26's update). In its waiting state (1) it needs the hero inside his box
  (`sub_08068AD4`, 64 px) and a new key in mask 0x42 of gEwramData+0x16 (UP; also bit 1, INFERRED B). It then picks a
  **conversation number** into his +0x14 by event flags:
  - event 0x3A set (`sub_0805B864`, the true ending's scene): 0x2C the first time (sets 0x32), else 0x2D;
  - otherwise flag 0x26 and not 0x31: 0x2B (sets 0x31);
  - else 0x25 and not 0x30: 0x2A (sets 0x30);
  - else 0x2E and not 0x2F: 0x29 (sets 0x2F);
  - else 0x2D.

  0x2D is his short welcome; 0x29 is the long first meeting, with Soma's replies. In 05-07 his talk chose 0x2D in the
  checks (measured from the mutation's string: entry 45).
- **The string is the conversation number.** `sub_08067934(conv)` asks Aria's string lookup `sub_08041434(conv)` for
  string table entry 0x29-0x2D (41-45). It stores the result at gEwramData+0x40C (index at +0x418, 16 bits), sets the
  text window (`sub_08040748(0, 0, 31, 4)`) and puts the glyph tiles at 0x06004000.
- **Then the shop.** State 2 runs the dialogue (`sub_08067A04`) every frame until the string's end. Then `sub_08067898`
  closes the box and `sub_0805AF68` opens the shop (menu state 9). So BUY / SELL / EXIT comes after his whole talk, not
  inside it (measured: 6-16 frames after the last page's A). Back from the shop (state 3), +0x14 is 0x2D again, so
  talking to him again starts the talk over.
- **The text's codes** (Aria's own dialogue, read in entries 41-45 and across the whole table):

  | Code | Meaning |
  |---|---|
  | `01 00` | header (the reader starts after it) |
  | `03 PP` | portrait (Hammer's is 06); the box opens with it |
  | `07 NN` | the speaker's name, string NN (Hammer's is 09) |
  | `06` | new line |
  | `05` | wait for A |
  | `05 09` | after the wait, a new page of the same box (the text is cleared) |
  | `05 04` | after the wait, the box closes; a new `03` opens the next speaker's |
  | `0A` | end |

  Also `01 xx` (a string within), `02 xx` (a scene's cue) and `08 xx`; none appear in his conversations. Hammer's own
  consecutive pages use `05 09`, and his last box ends `05 04 0A`.
- **The box** (VERIFIED by `tools/spikes/hammer-text/measure.py`: our own text, screenshots looked at, the glyph tiles
  compared pixel for pixel):
  - **3 lines a page.** With a portrait the window is `sub_08040748(0, 0, 0x1F, 3)`. None of Aria's 1,437 dialogue
    boxes has a fourth line on a page (983 third lines, counted from the ROM). A fourth line would wrap to the top row.
  - **176 pixels a line.** The font is proportional: widths are 2-6 px (table at 0x080E2B4C), and glyphs are 12 rows,
    one bit a pixel, 14 bytes a character from 0x20 (at 0x0850A136). The pen wraps by itself, mid-word, at 180 px (30
    cells of 6 px), but the box's tile map shows only 22 tiles (176 px) of each row. A 176 px line shows whole; a
    180 px line has its last letter cut at 176. Aria's own widest dialogue line is 175 px.
  - **The characters.**
    - ASCII, except `*` and `@` (blank glyphs), `\` (drawn as a yen sign), `^` (drawn as a tilde) and `` ` `` (drawn as
      an opening quote).
    - The apostrophe is curly (’, code 0x27, as in Aria's own "you've"), and the double quote is a closing one (”).
    - Accented letters at their Latin-1 codes: À Á Â Ä Ç È É Ê Ë Ö Û Ü ß à â ä ç è é ê ë î ï ô ö ù û ü.
    - « » at their Latin-1 codes; Œ œ at 0x90 and 0x91.
    - All of these were seen drawn in the box. There are no Spanish letters (Í Ó Ñ ñ á í ó ú and the like).
  - **Pages.** The reader's index is 16 bits, so the engine itself has no practical limit. The writer caps a
    conversation at 8 boxes (our own cap, easily raised).
  - **Typing.** The dialogue's state is the low nibble of gEwramData+0x414: 2 while the portrait opens, 4 while typing
    (about a letter a frame), 1 while waiting for A with the page typed.

### 8.2 What is built

- **`text/hammer-garden.txt`.** UTF-8. Lines starting with `#` are notes. Every other line is one line in his box, and
  a blank line starts a new box (A between boxes; after the last, his shop). The file's header gives the lead these
  rules and the limits.
- **`tools/hammer_text.py`.**
  - It reads the file and checks it against the box: 3 lines a box, 176 px a line using the ROM's widths, 8 boxes, and
    the font's characters (typographic quotes become the font's own).
  - It refuses with every problem at once, each naming the file's line and the limit, for example "text/hammer-garden.txt
    line 7: 180 pixels wide; a line holds at most 176 (it fits up to ...)".
  - It writes `01 00 03 06 07 09`, each line followed by `06`, `05 09` between boxes, and `05 04 0A` at the end.
  - `python3 tools/hammer_text.py check` prints the boxes and each line's width without building.
  - 16 unit tests (`tests/test_hammer_text.py`) cover the format, the encoding and each refusal. They also check the
    committed file: the lead's words, every one and in order, within the limits even at 6 px a character.
- **The build** (`build_combined.py`).
  - In every image with the ship (`ship_depart`, where `ship.c` makes Hammer in 05-07), it checks the file with the
    user's ROM's font and writes `<out>/gen/aria_hammer_text.h`.
  - `--hammer-text FILE` names another file. `combined.json` `hammer_text` records the file, the boxes, the size and a
    SHA-1.
  - The Makefile's bundle depends on `text/`, so `make rando` rebuilds the bundle after an edit.
- **The code** (`src/aria/text.c`).
  - The tail of Aria's string lookup (patch `goal-text`, lane GA's site 0x08041462, the table's read) is now
    `aria_goal_text` in text.c. In 05-07 it answers entries 0x29-0x2D with the lead's text. Otherwise it asks the
    goal's entries (`goal.c` `aria_goal_entry`, AOF_GOAL: the books and the scene). Anything else is Aria's.
  - `goal-text`'s define is now `AOF_ARIA_TEXT` (the goal or the ship): the same site and guard, applied in more images.
    Granted by the coordinating session, 2026-11-26 (R2-ram.md).
  - The text is 98 bytes in the Aria unit's region.
- **Resources**: no RAM, no new patch site, no OBJ tile, palette row or seed-region range.
- **Images that do not change.** Without the ship or the goal the hook is not applied and text.c is empty. `make demo`
  is 6d9fd387 and `make demo-mars` 86395053, before and after (VERIFIED, this branch). `make samus-mode` changes, from
  c85a6d07 to dac59f5a.

### 8.3 The lead's line, as it shows (VERIFIED: `hammer-text-samus` and `-soma`, screenshots looked at)

| Box | Line 1 | Line 2 | Line 3 |
|---|---|---|---|
| 1 | Hey there! (54 px) | That’s a fancy ship (101 px) | ya got there. (69 px) |
| 2 | No wonder yer so popular (130 px) | with the ladies! (77 px) | |

The line is split at the lead's natural breaks: a new line after "Hey there!", and a new box where the comma was. Every
word and mark is kept; since "Hammer's line, punctuation" (the lead, 2026-11-26) the first box ends with a period and
the second begins "No" (lane I2, batch 15: `hammer-text-samus`, `-soma` and `-00` PASS, both pages looked at); the apostrophe is the font's own (curly). His shop then opens with the endgame stock. The ship's sprite
stands in front of the box's darkened band and under the text; the text stays readable (looked at).

### 8.4 Checks (`tools/emu_checks/hammer_text.py`)

The box is read from RAM and video memory: the string the dialogue reads (gEwramData+0x40C), and the ink pixels of each
typed page in its glyph tiles. These are compared with the page as drawn from the ROM's font, the way Aria draws it
(12 px rows, the pen starting at x 0). In the spike, all three pages matched pixel for pixel, accents included; that
is why the comparison can be trusted.

| Check | What | Mutation (each run, each failing) |
|---|---|---|
| `hammer-text-HERO` | The ship-garden image, New at the landing, Stay, UP beside him. Each page is the file's: the image's compiled text, found exactly once in it, is the string the dialogue reads, and the pixels are equal. After the last page his shop opens by itself, and BUY sells pool 2. | `aria` (`ARIA_MUT_HAMMER_TEXT_ARIA`: Aria's lines in 05-07, his 0x2D; the pages differ) |
| `hammer-text-00` | 00-00, a fresh game as Soma at the right door, flag 0x2E poked, the room entered again, UP beside him. The dialogue reads Aria's own string for his chosen conversation (0x29), and its first page is Aria's. Run in an image with the ship (P) and in one with the goal as well (G, the randomizer's kind). | `anyroom` (`ARIA_MUT_HAMMER_TEXT_ANYROOM`: the file's text in every room) |
| `hammer-text-books` | An image with the ship and without the goal (P): the Ancient Books' descriptions (ITEM USE, books 1 and 3) are Aria's own. Their rows equal those of the goal image built with `ARIA_MUT_GOAL_NO_TEXT`, and differ from the goal image's seed text. | none; the seed's text being told apart is the yardstick |

Runs (2026-11-26, this branch):
- The four `hammer-text-*` checks PASS. `aria` fails both `hammer-text-HERO`; `anyroom` fails `hammer-text-00` (P and
  G).
- `hammer-garden-samus`, `-soma`, `hammer-pool`, the eight `ship-garden-*`, `goal-books-mars-demo` and
  `goal-books-station-mars-demo` PASS. `GOAL_CASTLE_MUTATE=notext` still fails `goal-books-mars-demo`.
- `make guards`: 407 ok. `make test-unit`: 491 OK (one expected failure).
- `make rando-bundle`: the text is in the bundle's Aria unit, and the ROM scan is clean.
- `make web-equal`: PASS, seeds 1-3. `make rando SEED=1` gives AOF1-zf6LNtSprtVRSrY0SVaKBQA, image 9474e2a0, the same
  as the worker's.

### 8.5 For the lead: changing his lines

Edit `text/hammer-garden.txt` in any text editor and save it as UTF-8. One line in the file is one line in his box, and
a blank line starts the next box. The limits:
- at most 3 lines a box;
- about 29 letters a line (176 pixels: most letters 6, i 2, l : ; 3, j r t 5, space ! ' , . ( ) I 4);
- at most 8 boxes.

`python3 tools/hammer_text.py check` shows the boxes, or says which line breaks which limit. Any build makes the same
check and refuses a text that does not fit.

## 9. The ship full size, its tractor beam, and Hammer's hold (lane S of batch 16, 2026-11-27)

The lead (`00-lead-directives.md`, 2026-11-27, playtest notes on release 344b): "Can you make the ship full size and park
it up higher so that it matches the docking bay? Also can you have the tractor beam underneath function for the
save/swap function just as it did in the docking bay?", "Make sure there's an option to save progress at the Hammer
Ship", "The bottom of the ship graphic also looks a bit messed up, almost like a bad reflection", and "As for Hammer,
his dialogue needs to immobilize the player during. I was able to pause during dialogue and it really messed up the
screen". Sections 1-3 describe lane X2's half-size ship; this section supersedes them where they differ.

### 9.1 Fusion's own drawing, measured (`tools/spikes/ship-full/dock_probe.py`)

- **In the docking bay** (Main Deck room 0, the Samus playtest mode's image, New as Samus): the gunship is Fusion's two
  frames as `tools/ship_gfx.py` composes them, its origin at screen (128, 144), where Samus's feet stand; 18 OAM
  entries, the cockpit's 4 first, then the beam's, then the body's 14, all OBJ priority 2 (VERIFIED, OAM read).
- **The bad reflection.** Fusion animates the body's colours 11-15 (OBJ row 9): `GunshipUpdatePalette` (mf gunship.c;
  its literal at 0x08020258 is 0x082F474E, `sGunshipFlashingPal` 0x082F4738 + 11 colours) copies them from one of the
  flashing palette's 7 rows every 8 frames, rows 0, 1, ... 6, 5, ... 1, 0 (96 frames a cycle). VERIFIED in the bay:
  palette RAM row 9's colours 11-15 took exactly those rows, 8 frames apart. The sprite palette's own colours 11-15 are
  all 0x1084, a dark grey (VERIFIED, read from the ROM, the same on the MARS bases), and those five colour the
  underside's panels and lights: lane X2's ship used them, so its underside was a flat dark shape under the hull (the
  lead's "bad reflection"), made worse by the half-size sampling of the struts and the arc (INFERRED from the
  pictures). The composition itself is right: VERIFIED, our full-size composition from the ROM, coloured with the
  bay's palette RAM, equals the bay's screenshot on 10,576 of its 10,792 opaque pixels; the 216 others are where Samus
  stands in front of it.
- **The beam** (VERIFIED, OAM read during her release): up to six segments under the hatch, each Fusion's bar (32 x 8,
  the bar 3 px tall at rows 3-5; frames 1 and 2 narrow it to 30 and 28 px in two 16 x 8 halves), sliding down a pixel
  a frame from 52 px above her feet; she is lowered a pixel a frame (59 frames).

### 9.2 What is built (`src/aria/ship.c`, `swap.c`)

- **The picture.** Fusion's own two frames at full size (192 x 104), drawn as Fusion draws them: each part's tiles
  copied as Fusion's 2D blocks into Aria's OBJ slots 8, 9 and 10 (169 tiles, and the bar's three widths composed into
  12 more: 181 of the 192), the parts in Fusion's order (OAM 98-101 the cockpit, 102-113 the beam's bars, 114-127 the
  body; the body's right half is its left half mirrored, as in Fusion). Its palette is Fusion's, rows 12 (Fusion's 8)
  and 13 (Fusion's 9), with Fusion's flashing of colours 11-15 (the same steps, from the image's own Fusion half).
  Copying takes under a frame (X2's per-pixel composition took about four). OBJ priority 2, the room's sprites' own:
  the room's foreground (BG1, priority 1) stands in front of it.
- **Parked high.** Its origin (Fusion's point under the hatch) at screen (160, 104): its top at the screen's top, the
  dome's top 18 px behind the room's lintel and the right wing's tip behind the pillar (both BG1), its legs clear of
  the ramp, of Hammer and of the lift's column (the lift passes in front of its left wing). The hero lands at x 160 as
  before; the beam reaches him from the hatch, 92 px above the floor (52 in the bay). 16 of its 18 parts are on the
  screen; the right wing's two outermost lie at x 240-255. (VERIFIED by looking: `build/ship-full/look-*`.)
- **The landing.** The ship comes down from above the screen (72 frames), then its beam lowers the hero a pixel a frame
  from the hull (17 px above the origin: the hull's lowest pixel over the hatch) to the floor; the hero shows from the
  top down as the beam's front passes him (WIN0, OBJ off below the front in the beam's 32 px column), as before. A
  swap's re-entry at the ship (the landing's arrival again, the ship standing) is lowered the same way.
- **The tractor beam, as in the docking bay.** Standing under the hatch (within 10 px of x 160, on the floor) for 36
  frames, having come in from outside (`GunshipIdle`; the beam comes down to him meanwhile), the beam takes the hero:
  held and locked for 30 frames (`GunshipLockingSamus`), then taken up a pixel a frame (the hero and the beam vanish
  from the floor up: the window's top rises to the hull). In the ship both heroes are refilled (`aria_ship_refill`)
  and asked. Save is the kernel's commit at the ship (`aria_landing_commit`); Swap is the swap (`aria_landing_swap`);
  Cancel (or B) does nothing. After Save and Cancel the beam lowers him again, and he must step out from under the
  hatch before it takes him again (`GunshipSamusReleased`). Walking through under the hatch takes nobody. No flight
  (the lead's Reading of 2026-11-26).
- **The question is the docking bay's** (`src/fusion/swap.c`, the ship's prompt without its flight): "Save, or swap
  characters?" over Save, Swap and Cancel at the beam; "Save the game?" when the seed's rule offers no swap
  (`swap_offered`, as the station's `SWAP_OFFERED`). The cursor starts on Save; LEFT and RIGHT move it without
  wrapping; B is Cancel where Cancel is an answer. **Reading:** the landing's own question (its arrival, the first time
  and after a swap) asks the same with Save and Swap only: it is the checkpoint the lead asked for on 2026-11-21, and
  Save is what Stay was (the same commit), now named plainly ("Make sure there's an option to save progress").
- **Holds.** Every hold of the ship's and of the landing's question is a scene's (gEwramData+0x42C bit 0 and
  SetPlayerInput) and keeps the pause shut while it lasts (gEwramData+0xA074 bit 1 cleared; set again when the hold
  ends), as `Object20Update` does for a talking scene (cvaos code_08050A3C.s: `sub_0800C5A8(0)` while bit 0 is set,
  `sub_0800C5A8(1)` otherwise).

### 9.3 Hammer's lines and the pause (`tools/spikes/ship-full/hammer_pause.py`, `question_pause.py`)

- **Vanilla, measured** (00-00 in a fresh game, Hammer met): his talk holds the hero (LEFT moves nobody), and START
  during his lines skips to his shop (`Object20Update` sets the dialogue's state to its skip), never to the pause.
  The pause is kept shut by `Object20Update` (above). VERIFIED for Soma; the same in 05-07 for both heroes, with START
  pressed 1, 6 and 20 frames after UP, after the last page, in his shop and as it closes, and with B starting the talk;
  SELECT and L+R during his lines do nothing either.
- **Not reproduced as reported.** No timing of START during his lines opened the pause or moved the hero, for either
  hero, with or without the goal (the randomizer's kind), on m1 43eaa87 (VERIFIED, every case above). Only UP and START
  on the same frame opened the pause, and then his talk did not begin (the screen was whole after it). The lead's exact
  steps are asked for.
- **The mechanism that damages the screen** (cvaos main.c): START toggles gEwramData+0xA074 bit 0, the world's stop,
  whenever bit 1 allows the pause, and the pause then opens only if nothing holds the hero. So START while one of our
  boxes holds the hero, with bit 1 left set, stops the world without a pause and leaves it stopped. Measured with this
  lane's breakage `ARIA_MUT_SHIP_PAUSE` in an image without Hammer (whose `Object20Update` otherwise clears bit 1
  every frame while anything holds): START at the landing's question set bit 0 with the question still up, and the
  beam never took him afterwards. Our boxes now clear bit 1 while they hold, as Aria's scenes do.
- **Checks** (`tools/emu_checks/hammer_hold.py`): `hammer-hold-00` (vanilla's Hammer, the yardstick) and
  `hammer-hold-HERO` (05-07: his lines hold and keep the pause shut; in an image without Hammer, START at the landing's
  and the beam's question neither opens the pause nor stops the world, and the pause opens again once the beam has let
  him go). Breakages: `unheld` (`ARIA_MUT_HAMMER_UNHELD`: whatever holds the hero outside our questions is let go every
  frame) reproduces the lead's two symptoms: Soma walked from x 78 to 55 during his lines and START opened the pause;
  `pause` (`ARIA_MUT_SHIP_PAUSE`).

### 9.4 Resources (granted by the coordinating session, 2026-11-27; R2-ram.md)

| What | Use | Measured free |
|---|---|---|
| OBJ slot 10 (tiles 0x300-0x30F and the rows below), with slots 8-9 as before | marked in use in Aria's slot table only while the ship is drawn in 05-07 | `room_probe.py`, after the landing, walking and attacking: with lane X2's ship slots 10-14 free with Soma, 10-11 with Samus; with the full ship (10 held) 11-13 free with Soma, 11 with Samus |
| Shadow OAM entries 98-127 (in place of 124-127) | in 05-07 while the ship is drawn | Aria's highest entry below 98: 79 with Samus, 70 with Soma (770 frames walking, jumping and attacking with B, DOWN+B, UP+B); no entry of Aria's in 98-127 |

No RAM (the ship's 16 bytes; +4 bit 0x20 is "this code holds the hero"), patch site, palette row or seed-region range.

The grant's condition, X2's allocator steps (section 4) again with the full ship (`spikes/x2-neighbour-ends/ship_stress.py`,
now sampling OAM on every frame from the hero in play onwards; VERIFIED, 2026-11-27):

| Hero | Steps | Aria's highest entry | Ship's 192 tiles | Other entries on its tiles | Slots taken |
|---|---|---|---|---|---|
| Soma | standing; the Imp (R); Death's Sickle (B, twice); Legion (UP+B) and 75 frames on; the Giant Bat | 85 (the bat) | unchanged | none | the Imp 14, the Sickle 13, as with X2's ship |
| Samus | standing; a charge shot twice; three missiles | 87 (charge shots) | unchanged | none | her own 12-14 |

No entry of Aria's reached 98-127 on any frame; the ship stayed drawn (16 entries) through every step.

### 9.5 Checks and runs (2026-11-27, this branch)

`tools/emu_checks/ship_garden.py` is rewritten for the full ship and its beam (its header lists the steps);
`ship_swap.py` `ship-landing` and `goal_station.py` `goal-flight` follow the question's new order (Save first, then
Swap: Swap is RIGHT, A) and wait up to 400 frames for it (the beam lowers the hero first).

| Check | Result | Breakages run, each failing at its own step |
|---|---|---|
| `ship-garden-land-HERO` | PASS both; P: 2,784 of 2,784 pixels of the ship's middle are Fusion's drawing | `nodraw` (L, P), `nolower` (L: hidden), `noflash` (G, P: 331 pixels differ; both heroes), `halftiles` (G, P: 801 differ) |
| `ship-garden-save-HERO` | PASS both | `nocommit` (K1, K2), `nobit` (X, C), `notouch` (K2) |
| `ship-garden-refill-HERO` | PASS both | `norefill` (R), `notouch` (R) |
| `ship-garden-swap-HERO` | PASS both | `forget`, `nobit`, `notouch` (S) |
| `hammer-hold-00`, `hammer-hold-HERO` | PASS | `unheld` (H, both heroes), `pause` (Q, both heroes) |
| `ship-landing`, `goal-flight`, `hammer-garden-HERO`, `hammer-pool`, `hammer-text-HERO`, `hammer-text-00`, `goal-seal-mars-demo`, `goal-julius-mars-demo`, `goal-finale-statue-mars-demo` | PASS | |

Pictures for the lead: `build/ship-full/look-soma/` and `look-samus/` (`tools/spikes/ship-full/ship_look.py`: coming
down, lowering, standing, the beam taking him, its question, lowered again).

### 9.6 The lead's second report: Julius's door's barrier lifted Hammer's hold (2026-11-27)

The lead, on batch 16's own build (seed 1's endgame save, `00-lead-directives.md` 1f5558e): "Soma can still move and do
inputs during Hammer's custom dialogue. This still totally messes up on screen graphics if you pause and unpause during
this."

- **Reproduced on the lead's path** (`tools/spikes/ship-full/lead_path.py`: seed 1's release image 6e805b9a, the
  landing's save made by lane I3's `finale.py flight`, Continue in 05-07, Soma): during his boxes LEFT walked him from
  x 78 to 53, RIGHT and B moved and attacked, and START opened the pause (VERIFIED).
- **The cause.** In a seed's 05-07 after Graham, Julius's door is open (event flag 0x210, gEwramData+0x37E bit 0), and
  Aria's barrier at that door (object 0x06, `Object06Update`, vanilla's) sits in its state 2: once its own 48 frames
  have passed it clears gEwramData+0x42C bits 0 and 8 on every frame, waiting for a flag the goal never sets. VERIFIED
  by the tracer's store watch on 0x0200042C during his talk: vanilla 0x0804EFBC (`Object06Update`, called from
  0x0804ED52) wrote it on every frame, right after his talk had set bit 0 (0x08065F04) and his box 0x21 (0x08067958).
  His talk sets bit 0 only once, and `Object20Update` holds only while it stays set, so his hold lasted one frame and
  the pause was open (bit 1 of +0xA074 set again by `Object20Update`). The checks' images had the door shut (the
  barrier in its state 0), so they never saw it.
- **The fix** (`ship.c`): while his box is up in play (gEwramData+0x42C bit 5, set with bit 0 when his box opens and
  cleared with it when it closes; nothing else in 05-07 sets it), the hold is put back every frame as `Object20Update`
  would keep it: bit 0, SetPlayerInput(1, 0), and the pause shut (+0xA074 bit 1); it ends when his box closes. The
  barrier is left as it is (vanilla's, and lane GA's door). On the lead's path, rebuilt with the fix (`make rando
  SEED=1`), the hero no longer moved under any input and START took him to his shop as vanilla's START does (VERIFIED,
  the same save).
- **Check** `hammer-hold-door-HERO` (`hammer_hold.py`): the ship-garden image with the door's flag set before the
  landing's Save; his talk right after it (inputs on both boxes, START on the second, START again in his shop), again
  after his shop (START on his first box), and after a soft reset and Continue from that save. PASS for both heroes.
  Breakage `notalkhold` (`ARIA_MUT_SHIP_NO_TALK_HOLD`): FAILS for both heroes on all three talks, the lead's symptoms
  exactly (Soma walked 46 px, Samus walked and jumped, the pause opened).

## 10. Hammer's music in 05-07 (lane H of batch 17, 2026-11-27)

The lead (`00-lead-directives.md`, "batch 17"): "The Garden Hammer works now, but my first time talking to him killed
the garden music and didn't start the Hammer music, the second time talking to him did work though." The
directive: the first talk behaves as the second and as vanilla's Hammer in 00-00; his music starts, and the room's
music comes back as vanilla's does after him.

### 10.1 Vanilla (VERIFIED: read in `ref/cvaos` code_08060B98.s and code_08013960.c; measured by `hammer-music-00`)

- **His code** (`sub_08065DB8`, scene 26). The talk's start (state 1) calls `sub_08013E18(0x26)` (song 0x26 stopped
  and taken off the room's sound list at gEwramData+0x254C4) and `sub_08013CF0(0x1E)` (the room's music,
  currentSong at gEwramData+0x90, stopped; currentSong := 0x1E; PlaySong(0x1E)). His shop's end (state 3) calls
  PlaySong(0x1041) (music player 1's volume down to 0, 25 a frame, then stopped), sets gEwramData+0x254CC := 0x26
  and currentSong := 0, then PlaySong(0x26). Song 0x26 is 00-00's own sound, written into his code.
- **The songs** (Aria's `gSongTable` read from the ROM): 0x1E "Hammer Company", 5 tracks, priority 50, music player
  1; 0x26 the outdoor wind, 3 tracks, priority 100, player 0; 9, the Floating Garden's, 5 tracks, priority 50, player 0.
- **In 00-00** (our image's 00-00, Aria's code there unpatched): player 0 plays 0x26 (gEwramData+0x254CC 0x26,
  currentSong 0). UP: player 0 stopped and 0x1E started on player 1 one frame later; it plays through his lines and
  his shop. His shop's end: 0x26 plays again from its start one frame after his scene is back in its waiting state,
  and player 1 has stopped 154 frames later. The second talk is the same (conversations 0x29, then 0x2D).

### 10.2 The lead's path (VERIFIED, `tools/spikes/hammer-music/probe.py`)

Release c519's seed 1 (image fd2e93f2) and its endgame save (c75910a3). The probe reads music players 0 and 1 (song,
status, priority), the room's bookkeeping above and his scene's state every frame, and records the mixer's output
(the tracer's audio) in windows: 60 frames before UP, 90 from UP (his lines), 200 after his shop.

- **The flight** (lane I3's `finale.py` steps: Continue in room 44, the Omega, the flight, the landing, Save), then two
  talks. Before the first, player 0 plays the Garden's song 9 (currentSong 9). The first talk (conversation 0x2C:
  the save has the true ending's flag 0x3A, so the first talk is 0x2C and sets 0x32) stops it and starts 0x1E on
  player 1 one frame after UP; it plays through his lines (output level 2232) and his shop. After his shop: song
  0x26, 00-00's wind, on player 0, currentSong 0, gEwramData+0x254CC 0x26; player 1 stopped 154 frames later. The
  second talk (0x2D) stops the wind and starts 0x1E the same way (level 2224). After it: the wind again. The levels:
  before the first talk 2666 (the Garden's music), before the second 843 (the wind alone), after each 1610.
- **Continue** from the landing's save (lane I3's, 43d77662): the same.
- **Variants**, each with the same first talk (0x1E started, the level of his lines 2224-2850): Swap at the landing
  (Samus); the beam taken, Cancel; the pause opened and closed first; START (at once, or after 60 frames), B, R, L+R,
  SELECT, or LEFT, RIGHT, B, DOWN+B, START during his first box; his talk begun with B, UP+B or DOWN+B (B is one of
  its keys); R beside him first; B or R held on the way to him (Samus too); the other title theme before the Continue
  (the save's directory counter set to 34 by `reseq.py`; 33 rolls Aria's).
- **Not reproduced: a first talk without his music.** On no run did 0x1E fail to start or play more quietly on the
  first talk than on the second.

### 10.3 The cause

- **VERIFIED: the first talk and the later ones differ in what plays before them.** Before the first, the Garden's
  music. After every talk, 00-00's wind (his state 3's song 0x26), for as long as the hero stays in 05-07. So the
  first talk ends the Garden's music for good ("killed the garden music"), and every later talk begins and ends over
  the wind. None of the suspects named for the lane changes this: the landing's and the flight's music state is
  Aria's own (song 9, chosen by the room load), our spawn of Hammer and the custom text touch no song, and lane S's
  hold and Julius's barrier hold or free the hero only.
- **"Didn't start the Hammer music": not reproduced on the lead's steps as far as known; a real cause found for
  Samus.** In Aria's driver the one way a song does not start is `StartSong`'s refusal: the player busy with a header
  of higher priority (his is 50). His shop's end stops player 1, so a second talk finds it free. What plays on player
  1 in 05-07 (`spikes/hammer-music/p1_survey.py`, VERIFIED, player 1 read every frame):
  - the landing (the ship coming down, the beam lowering the hero, the question) and its Save: nothing, for either
    hero (the question's sounds 0xF1 and 0xF3 are player 5's; ship.c plays none). The lead's "talked right after
    landing" (relayed, and then "not certain") does not reproduce it;
  - Soma: every red soul equipped and cast, every blue soul held, his swing, jumps, slide: only songs 148 (priority
    50) and 351 (40). None above his;
  - Samus: her two-track sounds go to player 1 at 55-100 on Aria's scale (`src/samus/sound.c`). Her Screw Attack
    (Fusion 0x70, 56, 17 frames a turn while she spins), her bomb's blast (0xDE, 66, 41 frames) and her landing after
    it (0x75, 56). UP during a spin jump beside him begins his talk in the air with the Screw Attack still sounding:
    his talk began, the Garden's music stopped, and 0x1E never played (output level 388 in his lines against 2205):
    the lead's words exactly, as the second talk then works. A bomb set as his talk begins (B, in the ball): its blast
    takes player 1 from his song during his lines, and it never comes back.
  Which of these the lead met is not known (INFERRED: Samus's, if it was this; nothing of Soma's can).

### 10.4 The fix (`src/aria/ship.c` `hammer_music`)

- In 05-07, while our Hammer stands, once his state 3 has started 00-00's sound (gEwramData+0x254CC 0x26 with
  currentSong 0, which nothing else makes in 05-07), it is stopped (`sub_08013F38`, symbol `aria_room_sound_stop`)
  and the room's music is chosen again by Aria's own rule (`sub_08013960` with &gEwramData->unk_60, symbol
  `aria_room_music`: what the room load calls, and what his own meeting scene in 02-05 calls at its end). His fade on
  player 1 is left as it is. Every talk now begins over the Garden's music and ends on it, as vanilla's in 00-00
  begins over 00-00's sound and ends on it.
- **On the lead's path, rebuilt with the fix** (VERIFIED, `probe.py`): the c519 release's seed 1 from its own
  seedspec (`build_combined.py --rando --seedspec`, which gives fd2e93f2 byte for byte at m1 c5a34f8, e5539b14
  with this fix and 003481f6 with the next one too), the same endgame save, the flight and two talks, then a Continue and two talks: song 9 back on
  player 0 on the frame his scene is waiting again (playing on the next), 0x26 never on player 0, player 1 stopped
  154 frames later; the two talks alike (levels 2232 and 2230 during his lines, 2952 and 2952 after).
- **His song holds player 1** (the coordinating session's follow-up: "his song must still start"). While currentSong
  is his (his talk and his shop: his start sets it, his state 3 clears it), and player 1 holds another song or has
  his stopped, ship.c stops the player (PlaySong(0x1031), MUSIC_PLAYER_STOP(1)) and asks for 0x1E again. It runs after
  his update in the same frame, so a refused start is put right on the frame his talk begins, and a sound that takes
  the player on the frame it does (her sound is cut there). Only in 05-07, only for his song; the players' table and
  the song table are read from the ROM (`aria_mplay_table`, `aria_song_table`). VERIFIED (`hammer-music-samus` R and
  X): over her Screw Attack his song starts one frame after his talk begins (level 2205); after her blast and her
  landing it is back within a frame each time.
- **Resources:** no RAM, no patch site, no OBJ tile, palette row or sound (Aria's own routines and songs). Four
  symbols (two routines, each disassembled from the vanilla ROM against cvaos; two ROM tables, cvaos `gMPlayTable` and
  `gSongTable`, which the hero units name too).

### 10.5 Check (`tools/emu_checks/hammer_music.py`)

Each talk is judged by vanilla's rule of 10.1: **M** 0x1E starts on player 1 within 2 frames of his talk's
beginning, the room's song on player 0 is stopped, his plays until his shop closes (never missing for more than 2
frames running), and the output of his lines is not silent; **A** within 2
frames of his shop's end player 0 plays the room's own music of entry again with the bookkeeping of entry, no other
song plays there for more than 2 frames, player 1 is stopped within 200 frames; **S** the second talk is the first
again (the same music before it, its events at the same frames, its levels within 10 %).

| Check | What | Mutation (each run and failing) |
|---|---|---|
| `hammer-music-00` | vanilla's Hammer in 00-00 (hammer-hold-00's way in): two talks, M, A, S (its sound 0x26) | none: the yardstick; ship.c acts only in 05-07 |
| `hammer-music-HERO` | 05-07 on the lead's path: New at the landing, Julius's door open (flag 0x210) and flag 0x3A as in seed 1's endgame save, Save; two talks (M, A, S, the Garden's song 9); a soft reset, Continue from the landing's save, a third talk (M, A). Samus then, with hero_sound's kit: **R** a spin jump at him from x 100, UP on its 8th and 9th frames (her Screw Attack 0x70, 56, busy on player 1 the frame before his talk began: judged), M, A; **X** beside him DOWN, DOWN, B (his talk and her bomb): her blast 0xDE (66) and landing 0x75 (56) started on player 1 during his lines (judged from sound.c's record), M, A. Soma has no such sound (10.3), so no R or X | `wind` (`ARIA_MUT_HAMMER_MUSIC`, the fault as measured): A of every talk (0x26 on player 0 for 221 frames, currentSong 0), S (the second began over the wind), both heroes; `refused` (`ARIA_MUT_HAMMER_REFUSED`, his song not asked for again, as at d1e0c7e): Samus's R (no 0x1E at all, level 388) and X (199 frames without it after the blast); Soma's check passes with it (no step of his reaches the refusal) |

### 10.6 Runs (2026-11-27, this branch)

- First commit (d1e0c7e, the wind only): `hammer-music-*` PASS; `wind` FAILS both heroes; the 28 nearest checks
  (`hammer-*`, `ship-garden-*`, `ship-landing`, `goal-flight`, `goal-seal`, `-julius`, `-finale-statue-mars-demo`)
  PASS; `make test-unit` 503 OK; `make guards` 408 ok; `make samus-mode` 823e320a.
- With his song held on player 1: `hammer-music-00`, `-samus` (with R and X), `-soma` PASS; `wind` FAILS both heroes,
  `refused` FAILS Samus (R and X) and leaves Soma's passing (10.5). The 23 `hammer-*` and `ship-garden-*` checks PASS.
  `make test-unit` 503 OK (one expected failure). The full suite was not run.
- On the lead's path again (`probe.py`, the c519 seed 1 world from its seedspec, now 003481f6): the flight and two
  talks as in 10.4, his song never asked for again (nothing took player 1).
- Images: `make demo` f56435a8 and `make demo-mars` 571013e7 unchanged (no ship there); `make samus-mode` cd4eba08 to
  735119d7; `make rando SEED=1` gives AOF1-q1aLNtSprtVRMkszNlOKBQA, 01d9c3c0 (data version 6f362aedc401f544: a new
  bundle gives seed 1 a new world).
- The emulator checks number 519 (516 and these three); the count lines are left to the integration.
