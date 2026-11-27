# M14: the goal on the castle side (round R2, lane GA, 2026-11-22)

The combined randomizer's default goal (`m14-randomizer.md` 6) on Aria's side: the Ancient Books' text, Graham's
three rolled souls and what his defeat sets, Arikado's message, the sealed room before Julius where the ship lands,
the castle's point of no return, and both heroes against Julius and Chaos. The lead's decisions are
`00-lead-directives.md` 2026-11-16 (her true ending, her Julius and Chaos notes), 2026-11-21 (the goal, the books,
Graham's souls, Arikado, the finale's save rooms, option B) and 2026-11-22. SeedSpec's `goal` (`m14-seedspec.md` 4)
is the input. Lane GF builds the station's side; the two meet only in the kernel's world flags.

Everything below is built into images made with **`build_combined.py --goal`** (define `AOF_GOAL`, needs the hero
units; the world flag needs `--one-pool`'s block) and a SeedSpec (`--seedspec`, lane P's interface). Without `--goal`
an image is as before, except three changes that every image with the hero units gets (sections 4.3, 7.3 and the
landing's record): they are named where they come.

## 1. Results

| Piece | State | How it is known |
|---|---|---|
| The books' text, "Soul (Holder)" (the lead: "Gladiator (Biphron)") | Built | `goal-books`; screenshots looked at |
| Graham's three rolled souls, equipped by whichever hero is active | Built | `goal-graham` (Samus); Soma not run (8) |
| World flag GRAHAM set when he is beaten with them | Built | `goal-graham` (the live block's world row) |
| Arikado's message after Graham | Built | spike screenshots looked at; no check judges the words (8) |
| The room before Julius (05-07) sealed; the ship lands there | Built | `goal-seal`, `ship-landing` |
| Aria's own barrier smoke over the seal (the lead, 2026-11-22: "Yes") | Built | `goal-seal` (against the barrier's own smoke); screenshots looked at |
| 05-07 against the lead's description of the room before Julius | Matches | `tools/spikes/goal-castle/before_julius.py` (section 9) |
| The books' text in Soma's menu on the station (batch 14: "the book text was fully vanilla") | **Repaired** | `goal-books-station` (3.5) |
| Her missiles on Graham's last phase (batch 14) | **Repaired** | `samus-graham-core` (5.3) |
| The red statue's shots hittable (batch 14; not the lead's orbs) | **Repaired** | `samus-chaos-orbs` (5.4) |
| Chaos's small homing orbs in his second phase (batch 14) | **Repaired** | `samus-chaos2-orbs` (5.6) |
| Chaos's statues lock while they live; the yellow drains nothing (batch 14) | **Repaired** | `samus-chaos-statues`, tightened (5.5) |
| The castle's point of no return | Built (the castle's part) | `goal-seal`; the door scan of section 4.1 |
| The castle's save rooms through the finale (11-01's) | Works, no change | `goal-finale-statue` |
| Samus against Julius: damage both ways, his talk and defeat, the Chaotic Realm's entry | Works, no change | `goal-julius` |
| Samus against Chaos: the statues, the second phase's arrival | Works (rounds before) | `samus-chaos-statues`, `samus-chaos-arrival` |
| Samus after Chaos (the lead, 2026-11-16: "Game crashes after beating Chaos") | **Repaired** | `goal-ending` |

## 2. Graham, measured (VERIFIED: `tools/spikes/goal-castle/graham.py`, MARS demo image and the goal image)

- **Where Aria decides the ending.** In the hit handler of Graham's first form, `sub_080D4C98` (cvaos
  `code_080D0998.s`, read). When that form's HP runs out it compares the equipped souls, `gEwramData+0x1325C`
  +0x0D (red), +0x0E (blue), +0x0F (yellow), with 0x2C, 2 and 7 (Flame Demon, Giant Bat, Succubus; the low byte of
  Fuse's soul code) and, if all match, sets bit 3 of +0x16 of his controller (the entity his +0x11 names). Measured:
  the handler is the first form's (slot 0x1E's +0x80); his second form's parts carry `sub_080D5E6C` and `sub_080D5E44`.
- **With the souls** (written into the equipped bytes; Samus as the hero): boss flag bit 0 (`gEwramData+0x37E`) at
  his second form's fall, then a long scene in 09-04 (string table entry 28: Soma's awakening, then Arikado), at its
  end event flag 58 (`0x02000340` bit 26), and the hero is free in 09-04 with Arikado standing there.
- **Without them**: boss flag bit 0, a short scene, and the hero is taken to 11-23: the bad ending.
- **For either hero.** The bytes are the active hero's: while Samus plays, Soma's player block is her host scratch
  (`m14-swap.md` 2.1) and her soul menu writes those bytes (INFERRED from the unit's design; her menu was not driven,
  the bytes were written). With them she took the true path.
- **The barrier before Julius.** 05-07 holds special object 0x06 at its left door (Julius's room). Its update
  (`Object06Update`, read) keeps a wall of three 16 px blocks and its smoke until boss flag bit 0 is set: it is gone
  once Graham is beaten, either way.

## 3. The seed table and the code

### 3.1 `castle_goal` (0x097EA000-0x097EBFFF; writer `tools/rando/patch/castle_goal.py`, in `TABLES`)

| Offset | Size | What |
|---|---|---|
| +0x000 | 1 | version (1) |
| +0x001 | 1 | what the seed gives: bit 0 the souls, bit 1 the books, bit 2 the scene (0 in an image built without a seed) |
| +0x002 | 3 | Graham's souls: the equipped bytes to compare, red, blue, yellow |
| +0x100 | 3 x 0x80 | the books' descriptions, Ancient Book 1 (red), 2 (blue), 3 (yellow), as Aria's item text |
| +0x300 | up to 0x1D00 | the true ending's scene after Graham (entry 28) with Arikado's last box replaced |

- **The souls** come from SeedSpec's `goal.graham.souls[colour].location`: the item there (its `id`, Fuse's code
  `aria.52a` -> 0x2A) must be that soul by name and of that colour (`soul_byte`).
- **The books** are SeedSpec's `goal.graham.books[].text` as Aria's item descriptions: `01 00`, the text, `06` (a
  line), `0A`. A text longer than 32 characters is split before its bracket into two lines (Aria's own descriptions
  are up to 33 characters a line; entries 374-376 are two lines each, VERIFIED by reading them). Unit test: every
  enemy name as the soul and as the holder fits.
- **The scene** is entry 28 of the image's own string table, copied at patch time (the user's ROM text, never in a
  committed file; a SHA-1 in the writer checks it is Aria's), with the text of Arikado's last box (the last
  `02 01 03 02 07 03` up to its `05 04`) replaced by the message (3.3). Everything else of the scene, his codes
  included, is Aria's.
- Pure Python, standard library only; lane P's `write_all` confines it to its table (VERIFIED, `test_patch`).

### 3.2 The code (`src/aria/goal.c`, `goal.s`)

- **`goal-text`** (0x08041462, the tail of Aria's string lookup `sub_08041434`, long jump through r0; since lane HD, 2026-11-26, the table's read is `src/aria/text.c` `aria_goal_text`, which asks `goal.c` `aria_goal_entry` and, in images with the ship, serves Hammer's lines in 05-07: `m14-ship-garden.md` 8): entries
  374-376 and 28 come from the table when its bits are set, everything else from Aria's table. The lookup's entry is
  already the Samus unit's gate (`samus-pickups-text`), so the hook takes the tail: both stand (VERIFIED: the image
  builds, the guards do not overlap, and `goal-books` reads the seed's text).
- **`goal-graham-souls`** (0x080D4CEC, long jump through r0 over the comparison, resuming at 0x080D4D0E):
  `aria_goal_graham` compares the equipped bytes with the table's souls (Aria's three when the table has none), sets
  the controller's bit as Aria does, and calls `kernel_world_set(ARIA, KERNEL_WORLD_GRAHAM)`.
- **When the flag is set.** At his first form's fall, where Aria fixes the true ending. The rest of the fight cannot
  be left but by death or a reset, and both drop live world flags with the rest of the live state (the kernel's
  contract, below). INFERRED; a death in the second form was not run.

### 3.3 Arikado's message (the lead, 2026-11-21: "Arikado shoud deliver that message after Graham is defeated")

Arikado already speaks after the true Graham (entry 28, measured above). His last box ("As long as my powers continue
to affect this place ... Go quickly!") now reads, in two pages of his own box:

> But the way there is sealed. / Another evil remains, and / you must defeat it first.
> Only then will the / Chaotic Realm open to you. / Go quickly!

VERIFIED by screenshots of the goal image (`build/goal-castle/sheet-read2.png`, looked at): his box, his portrait
and name, then Soma's own "I'm going..." as in Aria. The wording is a **Reading** (question 3).

### 3.4 The kernel's world flags (`src/kernel/save.c`, `kernel.h`; the coordinating session's specification)

`kernel_world_flags()` returns byte 0 of the active file's world row (block offset 0x2A0) from the copy the hero calls
read (live if valid, else committed), 0 with no block or row; `kernel_world_set(engine, bits)` ORs bits into the live
block the way `kernel_hero_write` writes it (`sb_update` gained a fifth argument, 0 for the two hero calls). They join
the checkpoint at the next commit and a death drops them. `--one-pool` images only: the block goes to version 3, used
0x2C0, with lane D's drops row and the world row (`layout.json` `shared_block.one_pool`, the edit of R2-ram.md;
`savelayout.py` defines `AOF_SAVE_SHARED_WORLD_OFF/_SIZE`, `_DROPS_OFF/_SIZE`; `test_save` updated). GA sets GRAHAM
(0x01); GF sets DESTRUCT (0x02), FLOWN (0x04) and MIMIC (0x08). Lane GF builds the same; lane I keeps one copy.

### 3.5 The books on the station (batch 14; the lead, 2026-11-26: "I had one seed where the book text was fully vanilla, but the spoiler log indicated they had been randomized")

**The cause.** The seed's book text reached only Aria's own menus. Aria's menus go through the hook in Aria's string
lookup (3.2). Soma's menu on the station (`src/soma/amenu.c`, ITEM USE: `str(0x15C + item)`) and the station's
pickup box (`src/soma/pickups.c`) read Aria's string table directly. So a book read as Soma on the station, or a
book picked up there, showed Aria's own text: "The first spirit is a demon from hell fires." for Ancient Book 1.
Whether a seed showed it depended on where the player read the books, not on the image.

VERIFIED, 2026-11-26: `goal-books-station` and its breakage. Screenshots looked at: the seed's "Gladiator (Winged
Skeleton)" with the fix, Aria's sentence without it.

**Ruled out** (VERIFIED, 2026-11-26: `tools/spikes/goal-castle/books_matrix.py`). Seeds 1-3 were made through the
release's patcher (`python3 -m tools.rando patch`, the bundle of `make rando-bundle`) for each of the page's four
presets with both castle palettes: 24 images. In every one:
- the `castle_goal` table has version 1 and bits 0x07;
- it holds the SeedSpec's three texts, which the spoiler lists;
- the goal's hook is in Aria's string lookup.

Other things that could not cause it (read):
- No seed table overlaps `castle_goal` (`layout.json`), and `write_all` refuses a writer that writes outside its
  tables.
- Every SeedSpec has `goal.graham.books`, which the schema requires.
- The page's pack holds the generator and the bundle together. The Samus unit's text gate answers only ids from
  0x7F00 up.

**The fix** (`src/soma/texts.c` `goal_book`, through `soma_text_override`, which both readers ask first). Strings
374-376 come from the `castle_goal` table on the same terms as in `goal.c`:
- an image with the goal's code (`AOF_GOAL`);
- a table of version 1 with its books bit set.

`ARIA_MUT_GOAL_NO_TEXT` leaves Aria's text in every menu; `SOMA_MUT_GOAL_BOOKS_ARIA` leaves it only on the station
(the old behaviour).

## 4. The sealed room before Julius and the castle's point of no return

### 4.1 The finale's geography (VERIFIED by reading the ROM's door and entity lists, `tools/aria_doors.py`)

- 05-05 (3 x 2 screens) has a hole in its floor at room x 613-667 (measured: a hero put above x 624-656 falls through,
  at 612 or 668 stands) which is its door 3 into **05-07**, the room before Julius (1 screen; its lift, object 0x29,
  rides x 112 between y 80 and 166, measured). 05-07's ceiling is its door back up.
- 05-07's left door leads to **05-06** (Julius), whose left door leads to **05-14**, a dead end whose object 0x15 takes
  the hero into the Chaotic Realm (measured: 11-32).
- **No other door** leads from 05-06, 05-07, 05-14 or any room of sector 11 to the rest of the castle, and none of
  them holds a warp point (special 0x1F). Save statues: 11-01, 11-18, 11-30. So closing 05-05 <-> 05-07 closes the
  whole finale off from the castle and the Garden.

### 4.2 The seal (`aria_goal_frame`, every frame in play from the HP display's hook, `doppel.s`)

In 05-05 the 16 px blocks 38-41 of block row 27 (x 608-671, y 432-447: a floor over the hole) and in 05-07 block row 1
(x 0-255, y 16-31: a ceiling under its door) are marked solid in Aria's own block bitmap (`gEwramData+0xF0C0`, read by
Aria's collision lookup while `gEwramData+0xA074` bits 6-7 are non-zero, as `sub_08002200` sets them, and by the
Samus unit's mirror of it). Measured: a seal in block row 0 of 05-07 stopped Soma but not Samus (she still reached the
door), row 1 stops both; a seal lower in 05-07 would meet the lift's top. Always on in a goal image:

- **before the flight** 05-07 is sealed (the lead: "which had previously been inaccessible");
- **after the landing** nothing leads back (the lead: "The player will not be able to return to the rest of the
  Garden, castle, or station, once they've initiated the destruct sequence"). The castle needs no world flag for it.

**Room edit, reported (CLAUDE.md):** no ROM data is changed; the two blocks are set at run time. **Not data-only**:
removing the doors leaves the hole open, a fall out of the room's bounds; covering it would need the room's tile data
in our region.

**The seal's smoke** (the lead, 2026-11-22: "Yes" to showing Aria's own barrier over the seal; `goal.c` 4). Aria's
barrier, object 0x06, is the dark smoke at 05-07's door to Julius until Graham falls. Its update (`Object06Update`
state 0, cvaos `code_08040A38.s`) makes two particles every frame, at its place plus random offsets (x +-4 px, up to
48 px above it):
- an effect particle, `sub_08045CEC(x, y, 0x10, 5)`, every other frame;
- a drifting one, `sub_08045B44(x, y, vx 0x1000 +- 0x200, vy +- 0x200, 7, 5)`, every frame, with its +0x5C set to 0x0E.

`aria_goal_frame` makes the same two particles with the same arguments over 05-05's hole while the hole is on screen.
They are spread over its 64 px width and 24 px of height, up from the floor's bottom at y 448, and drift either way.
Entities are placed in screen pixels: the barrier adds the camera, `gEwramData+0xA09A` and `+0xA09E`, before it sets
its blocks. The offsets come from Aria's frame counter, not Aria's random numbers, so the castle's enemies roll as they
did. There is no knockback; the blocks already hold the floor.

Measured (VERIFIED, 2026-11-22: `tools/spikes/goal-castle/smoke.py` and `goal-seal`, both heroes):
- **Over the hole**: 44 or 45 particles at once, x 581-692 and y 423-449, of the same two kinds (their update) as the
  barrier's own 43 in 05-07.
- **Drift**: the barrier's own drift runs rightwards, away from its wall, and carried the band 26 px past the hole's
  right edge. That is why the drift here goes either way.
- **05-07's end of the seal**: no smoke. 05-07's camera stays at y 48, so block row 1 (y 16-31) is never on screen.
- **Seen**: screenshots looked at, Soma beside the hole and Samus standing on it in the smoke.

A room request that places Samus at y 400 above 05-05's floor leaves her inside it, at y 447 and stuck. That happens
with or without the smoke and is not play: dropped from y 340, she stands at 431 and walks right across the seal.

### 4.3 The ship's landing (`crossings/aria.json` `ship-landing`, lane S2's arrival 0x8025, `"commit": 1`)

Moved to 05-07: header 0x08517790, sector 5 room 7, camera (0, 0) (the engine adds 48, measured 48), the hero at
room x 160 on the floor (feet y 191, measured; clear of the lift), screen y 143, facing left towards Julius's door.
05-07 holds no statue (its entities: the barrier 0x06 and the lift 0x29). Every image with the landing changes.

The landing held the hero through a story scene's hold (`gEwramData+0x42C` bit 0, which only `Object20Update` turns
into `SetPlayerInput`). 00-00 has a scene; 05-07 has none, and the hero walked 28 px under the question there
(measured, `ship-landing` L). **`src/aria/swap.c` `aria_landing_frame`** now calls `SetPlayerInput(1, 0)` every frame
it holds him (one marked line, apart from the statue's prompt, which lane GF changes). `ship-landing` passes with the
landing in 05-07 (VERIFIED). Its breakage `statuespot` no longer fails it: the statue's own routine gives the right spot
in 05-07 (it takes 0x30 off the camera only in some rooms); the record's spot is kept, as it is right in every room.

### 4.4 What the castle does not close (lane GF's)

During the escape the hero is on the station; a station exit linked to a castle transition is the station's to close
after DESTRUCT. Mina's and Arikado's "Return to the station?" is in 00-00 only (`mode.c`), outside the finale.

## 5. Samus against Julius and Chaos

### 5.1 Julius (VERIFIED: `tools/spikes/goal-castle/julius.py`, `goal-julius`)

On the true path (boss flag bit 0 and event 58 written), walking from 05-07 into 05-06: his talk (string 31) holds
her about 450 frames; then he fights; he hits her (e.g. 99 -> 50) and her fire takes his 6000 HP down (6000 -> 5475 in
about 300 frames of B taps); with his HP written to 1 she beats him, his defeat scene runs (about 1000 frames), boss
flag bit 2 is set, she walks into 05-14 and its portal takes her into 11-32. Nothing to repair. (The Grand Cross and
his crouching whip were repaired in round 7: `samus-grand-cross`, `samus-julius-crouch`.)

### 5.2 Chaos and the end (VERIFIED: `tools/spikes/goal-castle/chaos.py`, `goal-ending`)

His first phase's statues (`samus-chaos-statues`) and her arrival in his second phase (`samus-chaos-arrival`) are
round 7's. **After his second phase's core falls** Aria takes the hero to 11-40 (the castle falling, then the white
sky), where it puts the hero in state 0x11 and Soma's own update floats him there (his slot's y swinging 75-85) while
the scene holds him; then the scene takes him to 11-23 (Mina's shrine), 00-36 and the staff roll (game mode 6).
**Samus** has no such state: Fusion's gravity took her down through the sky's bottom edge, Aria began a door
transition there into no room (in-game sub-state 3, slot 0 at (407, 4)) and the screen stayed black: the lead's
"crash". **Now** (`src/samus/samus.c`, `sm_update`): while slot 0 is in state 0x11 in 11-40 her frame is not run; she
hangs where the scene put her until it moves the hero on. Both heroes then reach the staff roll (`goal-ending`). No
RAM. Her figure is not seen in the white sky (Soma's is; not looked into further); in the shrine scene she stands
beside Mina (screenshot looked at). The test runs every frame of hers. It cost 0.02 scanlines, and that was enough
to fail `samus-speed-mars-demo`, whose running-and-firing update was already at its limit: 84.04 without the test
and 84.06 with it (unrounded; at most 84 wanted, judged at one decimal). That was the same before her update's lap
and after its keys. Gating it on no keys is wrong, because the scene does not hold them: she fell in `goal-ending`.
`cell_cache_clear` now writes its 16 words as four stores of four registers instead of a loop, and with both changes
the update measures 83.985 (VERIFIED, 2026-11-22: the check's session with unrounded figures, the image with and
without `SM_MUT_ENDING_FALLS`).

### 5.3 Her missiles on Graham's last phase (batch 14; the lead, 2026-11-26: "MIssiles don't seem to do damage to Graham phase 3")

Measured with `tools/spikes/goal-castle/graham_missiles.py` (VERIFIED, 2026-11-26). Samus has the demo's whole kit:
beams wave and plasma, missile type 13 with MARS's figure 45.

**The parts of his second form:**

| Part | Enemy | HP | Defence | Hit handler | Notes |
|---|---|---|---|---|---|
| Two hands | 0x6F | 4000 | 73 | `sub_080D5E6C` | |
| Core | 0x6F | 2000 | 110 | `sub_080D5E44` | box x 112-127, y 115-130 |
| Body | 0x6F | 5000 | 80 | none | update `sub_080D5DF4`; covers the core |

With the hands down, the core is what is left: "phase 3".

**Damage is not the cause.** On a hand her missile hit with attack 155 (45 x 31/9) and took 85 HP a hit; her beam
took 44.

**What happened.** From under the core she fired straight up:
- **Beam:** 15-16 hits on the core a window. Its three wave parts sweep x 114-149, and plasma carries them through
  the body onto the core.
- **Missiles:** each missile struck the body first and ended there. The body has no hit handler, so the hit did
  nothing (10 hits on "defence 80", the core at 2000).

**What Aria does.** Aria's own attack reaches an enemy only through its handler; one with none takes and shows
nothing.

**The fix** (`weapons.c` `enemy_box`). An entity with HP but no hit handler no longer stops her shots. No damage
changes anywhere. A PA immunity is untouched; the only listed ones are contact attacks against bosses.

`samus-graham-core`: 9 missile hits on the core, 2000 to 1487; the body keeps 5000. Under `SM_MUT_SHOT_SHIELD`:
10 hits on the body, the core at 2000.

### 5.4 The red statue's shots in Chaos's first phase (batch 14)

**Not the lead's orbs.** The lead meant the small blue homing orbs of the second phase ("I was talking about the
small blue homing orbs on Chaos phase 2", relayed 2026-11-26); they are 5.6. This first-phase repair stays.

**What they are.** The small orbs are the red statue's spell: three shots, update `sub_080A33B8`, hit handler
`sub_080A3504`. Each has HP 0 and +0x72 bit 2 clear, so Aria lets the player reach them. Aria makes them in slots
past 0x48.

**The cause.** Her hit pass takes slots 0x1B-0x48 if they have HP, or a handler and are in reach. Past 0x48 it took
only entities with HP of their own. That rule came from Legion's corpses (`m7-sixth-report.md`). So no shot of hers
could ever hit an orb, whatever the beam. Measured with `tools/spikes/goal-castle/chaos_kinds.py`: 0 orb hits in 700
frames with a plain beam and with every beam.

**The fix** (`weapons.c` `high_hittable`, used by `high_live`). Past 0x48 the pass now uses the low slots' rule.

**Measured after the fix:**

| Beam | Aim | Orb hits in 700 frames |
|---|---|---|
| Plain | level | 1 |
| Every beam | level | 5 |
| Every beam | diagonal | 16 |

In `samus-chaos-orbs` the orbs lived 1271 slot-frames, against 1603 without the fix: her hits now end them. Under
`SM_MUT_HIGH_HP_ONLY`: 0 hits.

**Speed.** `samus-speed-mars-demo` after this repair, unrounded: her running-and-firing update 80.895 (at most 84),
the hit pass 6.405 (at most 6.5); after 5.6, 79.04 and 4.55.

### 5.5 Chaos's statues: locks while they live, no drain (batch 14; the lead, 2026-11-26: "The Chaos phase 1 statues didn't properly take Samus's abilities like we discussed"; "Remove the missile drain effect of the yellow statue. Just disable missile use while the statue lives")

**Before.** Round 7's lock (`m7-sixth-report.md` 27) took a colour's abilities only while its statue cast. Measured
with `tools/spikes/goal-castle/chaos_statues.py` over 900 frames: the red statue cast on about 100 frames, so most of
the fight she had every ability. The yellow spell also took a point of the MP word a frame, and that word is her
missile count while she plays: her missiles went from 10 to 0.

**Now** (`samus.c` `statue_lock`):
- **Each lock lasts while its statue lives:** in its slot with HP above 0. The lead's words are for the yellow
  statue; the red and the blue following the same rule is a **Reading**.
  - red: the Charge Beam, and any charge she holds;
  - blue: Space Jump and Screw Attack;
  - yellow: every missile.
- **No drain** (`life.c` `life_pull`). While the yellow statue lives, a fall of the MP word is not taken from her.
  She can't spend missiles then, so the fall is always the spell's. The word is written back to her count each
  frame. Her HUD's missile counter reads her own count, so it doesn't flicker.

**Measured in `samus-chaos-statues`:**
- From the end of his scene, all three colours are off on every frame, cast or not; her charge stays 0.
- Over a yellow cast of 312 frames and 120 frames of R with B, her missiles stay at 10 and no missile flies.
- When the red statue falls, the Charge Beam comes back at once (her charge reaches 79). The blue's and the yellow's
  abilities stay off.

**Breakages:**

| Breakage | Effect | Result |
|---|---|---|
| `casting` (`SM_MUT_LOCK_WHILE_CASTING`) | the old casting-only rule | fails: abilities on while not casting, charge 79 |
| `drains` (`SM_MUT_YELLOW_DRAINS`) | the yellow spell takes her missiles | fails: 10 to 0 |
| `none` | nothing locked | fails |

**Not done.** No message or sound tells her a lock is on, as before. Space Jump and Screw Attack were judged by her
equipment bits, not by driving jumps: Fusion arms neither without its bit.

The lead did not object to the red and blue locks lasting while their statues live (relayed 2026-11-26); the
coordinating session keeps it.

### 5.6 Chaos's small homing orbs in his second phase (batch 14; the lead, 2026-11-26: "Chaos mini-orbs were really hard to hit when shooting with a fully upgraded beam", then "I was talking about the small blue homing orbs on Chaos phase 2")

**What they are.** Measured with `tools/spikes/goal-castle/chaos_kinds.py PHASE=2` and `chaos2_orbs.py`, in 11-22
reached through his first phase's own death sequence (VERIFIED, 2026-11-26).

The second phase's kinds:

| Kind | Update | HP | Defence | Notes |
|---|---|---|---|---|
| Core | `sub_080A6ED4` | 3000 | 120 | |
| Four corner pods | `sub_080A4E80` | 3000 | 0 | |
| Worm of bones | `sub_080A62B8` and `sub_080A5A7C` | 0 | | no handler |
| Small orbs | `sub_080A537C` | 600 | 0 | hit handler `sub_080A55F0` |

The small orbs are made around the core and then come out at the player. Aria's gate (+0x72 bit 2) keeps them out
of reach for their first moments. After that they are in reach for about 75% of their slot-frames. Their box
(Aria's hitbox table) is **6 x 6 px**.

**The cause.** Her pass tested a shot's centre point against an enemy's box. Fusion tests the shot's own box: mf
`ProjectileCheckHittingSprite`, using `hitboxTop`/`Bottom`/`Left`/`Right`; her beam's is 5 px each way. So a shot
reached a small orb only on the frame its point lay inside 6 x 6 px.

**Before the fix.** No shot of any beam hit an orb in 900 frames, from a standing spot:
- plain and full beam, level and diagonal: 0;
- full beam charged: 1.

**The fix** (`weapons.c` `sw_hit_pass`). A shot reaches what its own Fusion box meets. The bomb's and the flare's
fixed reach stay. With nothing in the room to hit, no shot is looked at, which pays for the box reads.

**After the fix.** Measured with his core's and pods' HP kept up so her hits don't pace his fight:

| Beam | Orb hits, box test | Orb hits, point test |
|---|---|---|
| Full, diagonal | 7 | 0 |
| Full, charged | 8 | 1 |
| Full, level | 6 | not comparable (orbs came late in that run) |

**Plain beam against full.** The plain beam fired from the same spot scores 0: it doesn't pierce, so the corner
pods and the core in its path take its shots. The full beam's plasma carries through them. So in these runs the
full beam hits the orbs more than the plain one. The driven sessions stand still and fire; a player aims at the
orbs as they come.

**Speed.** `samus-speed-mars-demo` after this, unrounded:

| Figure | Measured | Limit |
|---|---|---|
| Her running-and-firing update | 79.04 | 84 |
| The hit pass | 4.55 | 6.5 (6.405 before; 00-00 has nothing to hit) |
| Beam phase | 94.2% | at least 84% |
| Missile phase | 90.9% | at least 85% (98.4% before: her missiles now hit 00-03's zombies more often) |

**Check:** `samus-chaos2-orbs`. 7 orb hits; under `SM_MUT_SHOT_POINT`, 0. (Reworked 2026-11-27 by R2 lane F into held-orb
tries, timing-proof: `m5-samus-speed.md` 11.6.)

## 6. Checks (`tools/emu_checks/goal_castle.py`; all VERIFIED by running them and each breakage, 2026-11-22)

One image for all (the MARS demo base, hero units, both pickup tables, `--one-pool`, `--goal`, a SeedSpec of the
module's own: Gladiator 0x2A, Curly 0x14, Quezlcoatl 0x1B, as seed 1 rolled them). Breakage: `GOAL_CASTLE_MUTATE`.

| Check | What | Breakage | Result under it |
|---|---|---|---|
| `goal-books-mars-demo` | ITEM USE, Ancient Books 1 and 3: the description's first line differs from Aria's, its second line blank (one line each) where Aria's has two | `notext` (ARIA_MUT_GOAL_NO_TEXT) | FAIL: Aria's text |
| `goal-books-station-mars-demo` (batch 14) | its own image (`make samus-mode`'s options with the goal): Soma on the station, his ITEM USE page on Ancient Books 1 and 3: the description box differs from the same image's with Aria's text, and book 1's from book 3's | `stationbooks` (SOMA_MUT_GOAL_BOOKS_ARIA) | FAIL: Aria's text on the station |
| `goal-graham-mars-demo` | S: Samus with the seed's souls: the true ending's scene in 09-04, boss bit 0, world GRAHAM set; V: Aria's own three: 11-23, the flag clear | `vanilla` (ARIA_MUT_GOAL_VANILLA_SOULS) | FAIL: S bad ending, V true |
| | | `noworld` (ARIA_MUT_GOAL_NO_WORLD) | FAIL: S's flag clear |
| `goal-seal-mars-demo` | both heroes: above 05-05's hole at x 616, 640, 664 they stand at y 431 (DOWN+A too); in 05-07 four jumps never reach 05-05; at each spot at least 10 effect particles over the hole, of exactly the kinds of Aria's own barrier's smoke in 05-07 in the same session (measured 44-45, two kinds) | `noseal` (ARIA_MUT_GOAL_NO_SEAL) | FAIL: both fall in and rise out |
| | | `nosmoke` (ARIA_MUT_GOAL_NO_SMOKE) | FAIL: 0 particles over the hole |
| `goal-julius-mars-demo` | Samus: his talk, his hits, her fire (3+ falls of his HP between his talk and the write), boss bit 2, 05-14, sector 11; Soma (yardstick): talk and hits | `nofire` (the check's own: no B in the fight) | FAIL: 0 falls |
| `goal-ending-mars-demo` | Soma and Samus after Chaos's core falls: 11-40, 11-23, 00-36, then game mode 6; never 300 frames in a room transition | `falls` (SM_MUT_ENDING_FALLS) | FAIL: she stays in 11-40, 700 frames in a transition |
| `goal-finale-statue-mars-demo` | both heroes in 11-01: UP opens our dialogue, Save makes a save | `nodialogue` (ARIA_MUT_SWAP_NO_DIALOGUE) | FAIL: the statue's own prompt |
| `samus-graham-core-mars-demo` (batch 14; `samus_late.py`) | his hands put down; from under his core, missiles fired up: 3+ missile hits on the core, its HP falls; his handler-less body keeps its HP | `shield` (SM_MUT_SHOT_SHIELD) | FAIL: 10 hits on the body, the core at 2000 |
| `samus-chaos-orbs-mars-demo` (batch 14; `samus_late.py`) | 11-20, her beam diagonally up for 700 frames: 3+ hits on the red spell's small orbs (measured 16) | `hponly` (SM_MUT_HIGH_HP_ONLY) | FAIL: 0 hits |
| `samus-chaos2-orbs-mars-demo` (batch 14; `samus_late.py`) | 11-22, his core and pods kept at 3000 HP; since 2026-11-27 (R2 lane F, `m5-samus-speed.md` 11.6) three tries, each a real orb in reach held 24 px ahead of one level missile of hers, the boxes sharing two rows and the missile's centre outside the orb's box: every try hits (until then her beam diagonally up for 1200 frames, 3+ hits, which hung on the timing) | `point` (SM_MUT_SHOT_POINT) | FAIL: 0 of 3 |
| `samus-chaos-statues-mars-demo` (tightened in batch 14; `samus_late.py`) | A: every colour off on every frame its statue lives, charge 0; A and B: her missiles kept through the yellow spell, none fired; C: the red statue beaten, the Charge Beam back alone | `casting`, `drains`, `none` | FAIL each (5.5) |
| unit `test_castle_goal` (7) | the writer: book text and its split, every name fits, the message's limits, the soul bytes and their refusals, no seed, a scene that is not Aria's refused, the defines | (negative cases inside) | |

**Two checks changed by 5.6's box test (batch 14):**

- **`goal-julius`.** Its Samus session tapped A from frame 1900 whatever Julius's state. A jump doesn't hurt a boss
  (lane PA), so the session passed only when a shot happened to beat him before that frame. With shots reaching
  more, her first shot after his HP was written to 1 beat him at once (frame 1301). His defeat then waited on its
  scene's lines, and she was still tapping B.

  Now she fires until her hit beats him, and A is tapped only through his defeat (state 0xF0). He is beaten (boss
  flags 0005) and she goes on to 11-32. `nofire` still fails.

  Measured with `tools/spikes/goal-castle/julius_trace.py`: his defeat (sub-state 3) makes a story scene and waits
  for its slot to empty. The scene ends on its lines with A.
- **`samus-damage`.** Its starting-beam step took a missile still flying from the step before ("attack 155"). It now
  counts only a beam's hit, as the missile step already counted only a missile's.

`goal-julius` has no breakage of the image's code: nothing was repaired there. `SM_MUT_FLASH_HOLDS` (`samus-graham`'s)
was tried and still passes (Julius's flash byte counts down, Graham's does not). Changed: `ship-landing` judges the
landing's room from its record (05-07); `test_save` and `test_patch` for the block's version 3 and the GA table.

## 7. Resources taken

- **Aria patch sites** (`"define": "AOF_GOAL"`): 0x08041462 (10 B, guard 14), 0x080D4CEC (8 B, guard 36). Since lane HD (2026-11-26): 0x08041462 (`goal-text`) is applied with `AOF_ARIA_TEXT` (the goal or the ship) and also serves Hammer's lines in 05-07 (`src/aria/text.c`, `m14-ship-garden.md` 8); the books and the scene stay the goal's.
  `m3-heroes.md` 6. No other unit names a site near them (VERIFIED: the build refuses overlaps; `samus-pickups-text`
  at 0x08041434-0x0804143B is next to it and apart).
- **Seed region**: table `castle_goal`, all of GA's range 0x097EA000-0x097EBFFF (used up to +0x300 + the scene).
- **Save chip**: the world row's byte 0 bit 0 (R2-ram.md's grant), through the kernel calls.
- **RAM, OBJ tiles, palette rows**: none. The seal writes Aria's own block bitmap and +0xA074 in two rooms. Its smoke
  takes Aria's own effect slots (0x49-0xCF, up to 45 at once in 05-05, as the barrier takes in 05-07) through Aria's
  own particle routines, which draw Aria's common effect sprites; two engine symbols (`aria_fx_puff`, `aria_fx_wisp`).
- **Shared code touched**: `src/kernel/save.c`, `kernel.h` (the world calls, as specified), `src/aria/doppel.s` (the
  HUD hook calls `aria_goal_frame` under `.if AOF_GOAL`), `src/aria/swap.c` (the landing's hold, one line),
  `src/samus/samus.c` (the ending's hold), `tools/build_combined.py` (`--goal`, one flag), `layout.json` (the block's
  version 3 and the table's note), `crossings/aria.json` (the landing's record: the generator's data version, and so
  every seed, changes with it, `m14-integration.md` 4.4).

## 8. Not done

- **Soma against Graham** in a check: his scripted swing did not land on the first form (its teleports); the
  comparison reads the same bytes for him. Samus equipping the souls through her soul menu was not driven.
- **Arikado's message** is judged by eye only.
- **A death after GRAHAM is set** in his second form (the flag dropped) was not run.
- The world flags DESTRUCT and FLOWN are not read by the castle: nothing of the finale needs them (the seal is always
  on). The castle's side never sees the station's escape.
- The full suite's counts and the images' SHA-1s are in the lane's report to the coordinating session.

## 9. Questions for the lead, and the answers (`00-lead-directives.md` 2026-11-22, "twelve answers", 6-9)

1. **Graham beaten without the three souls** gives Aria's bad ending (the credits, then the title, then Continue from
   the last save). Keep it, as Aria and Fuse's randomizer do? **Answered "Yes": kept.**
2. **The seal is invisible**: a floor over 05-05's hole and a ceiling in 05-07 that cannot be seen. Show Aria's own
   barrier (the dark smoke that stands at Julius's door until Graham falls) over the hole? **Answered "Yes": built**
   (section 4.2, the seal's smoke).
3. **Arikado's words** (Reading): "But the way there is sealed. Another evil remains, and you must defeat it first.
   Only then will the Chaotic Realm open to you. Go quickly!", in place of his last box of the scene. **Answered "Yes,
   for now": kept as written.**
4. **The room before Julius** is read as 05-07. The lead: "Not sure, it's entered via downward through a vertical
   transition and has one vertical platform, if that helps". **05-07 matches** (VERIFIED, 2026-11-22: the ROM's door
   and entity lists through `tools/spikes/goal-castle/before_julius.py`, the lift's ride measured in section 4.1):
   - **Entered downward**: through the hole in 05-05's floor, which is 05-05's door 3 at cell (2, 2), beyond the
     bottom edge of that 3 x 2 room. 05-07's way back is its ceiling door, cell (0, -1).
   - **One vertical platform**: its entities are the lift (object 0x29, at x 112, riding between y 80 and 166) and
     Aria's barrier (object 0x06, at x 8, at its door to Julius).
   - **Before Julius**: Julius's room 05-06 is entered only from 05-07, by its left door, and from 05-14 behind him.
   - **Others**: the only other castle room that is entered from above and holds exactly one lift is 07-29, which
     lies far from Julius. Other platform kinds were not classified.

   The landing and the seal stay where they are. Nothing moves before the lead chooses.
