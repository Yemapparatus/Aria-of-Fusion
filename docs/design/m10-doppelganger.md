# M10: the Doppelganger (Soma's round 4, lane D)

Soma's two equipment sets, A and B, swapped on the fly, in the castle and on the station. Our own code, built from the
behaviour (the lead, 2026-11-19: "Write our own"; `00-lead-directives.md`, the last two entries, commits 10d44e6 and
cfb6c87). Nothing of CopperSoul's QoL templates, diamondsoul's `vendor/qol`, `templates.json` or the QoL docs' hook
lists was read for code, bytes, sites or RAM; Aria's own routines were read in `ref/cvaos` and disassembled from the
vanilla ROM here.

Claims are tagged VERIFIED (measured or read here, how said), INFERRED or ASSUMED.

## 1. What was asked, and the Readings

- **Confirmed by the lead** (cfb6c87): it works for Soma **in the castle and on the station**; a set is his **souls,
  weapon, armour and accessory** (two full equipment sets, as Dawn of Sorrow's); **SELECT swaps and UP+SELECT opens the
  map**, on the station too. The lane's brief was written before that answer and asked for souls only; this lane built
  the confirmed scope (all six bytes).
- **Reading** (the directive's, not confirmed): LEFT and RIGHT on his **soul page** switch between A and B. Built on the
  soul page only, in both menus; the EQUIP page does not switch (a question for the lead, section 9).
- **Reading** (this lane's): "only exact UP counts": the map opens when UP is the only direction held as SELECT is
  pressed; UP-LEFT, UP-RIGHT (and DOWN) with SELECT swap.
- **Reading** (this lane's): set B starts empty (no weapon, no souls, no armour, no accessory), as Dawn of Sorrow's.
- **Reading** (this lane's): the soul page marks the set he wears with "A" and "B" on its title band, the worn one
  white, the other grey.

## 2. How it plays

| Where | Key | What happens |
|---|---|---|
| Castle, in play | SELECT (no UP alone held) | His six worn bytes (weapon, red, blue, yellow soul, armour, accessory) and the other set exchange; Aria's equip sound 0xF4; his stats as Aria's own equip computes them |
| Castle, in play | UP+SELECT | Aria's map, as SELECT was before |
| Castle, Aria's SOULSET | LEFT or RIGHT on the slot column | The same swap; the page redrawn (names, list, description, MP box, ATT DEF STR CON INT LCK); the mark follows |
| Station, in play | SELECT (no UP alone held) | The same swap on his record; the unit takes the weapon, souls and figures at once |
| Station, in play | UP+SELECT | Fusion's map, as SELECT was before (`m9-soma-menu.md` 2) |
| Station, his SOULSET | LEFT or RIGHT on the slot column | The same swap; the page redrawn; taken by the unit when the menu closes, as every change of his menu |

Only Soma: with Samus as the castle's hero (the visitor hook) or Julius, SELECT is vanilla's. A swap happens only where
the game would let him pause: in the castle the SELECT test itself is inside Aria's "may pause" branch (below); on the
station Fusion's own refusals of a pause are asked (a pad, a save, a download, a power bomb out, the world stopped,
pauses disabled, his death). A byte he no longer owns (an item sold, a soul he does not have) comes back empty.

## 3. Where set B lives: his kernel record

**The record's status area.** Soma's record is the 0x190 bytes of Aria's player block plus 0x10 status bytes
(`port-hero-records.md`), which every writer filled with zeros and every reader ignored (VERIFIED: `src/aria/
crossing.c` soma_native_store before this lane; `src/soma/hero.c` reads and keeps them as they are). They now hold:

| Payload offset (record offset) | Size | Field |
|---|---|---|
| +0x190 (+0x1A0) | 1 | 0xD6: the sets are here (anything else: B empty, A worn) |
| +0x191 (+0x1A1) | 1 | the set he wears: 0 A, 1 B |
| +0x192 (+0x1A2) | 6 | the other set, in the block's order: weapon (0xFF none), red, blue, yellow soul (0 none), armour, accessory (0xFF none) |
| +0x198 (+0x1A8) | 8 | zero |

The set he wears is the block's own six bytes (+0x0C..+0x11), as everywhere. No new chip row, no change to the shared
block's layout or version: the record's size, header and CRC are as before (the CRC covers the status bytes, as it
always did).

**The save contract** (`m3-hero-kernel.md` 7, `m1-front-end.md`). The record is written where it always was: at every
castle exit, SLEEP and statue (`soma_native_store`, which now takes the status bytes from `aria_dg_status`), at a
station exit and save (`soma_hero_store`, which re-reads the kernel's copy and so keeps them), and at once after a
station swap (`soma_hero_rec_commit`, as his menu does: an exit's live write, never a commit). So a statue or station
save commits the sets, a death and a Continue restore the checkpoint's, and a crossing carries them without committing.
VERIFIED: `doppel-castle` save and death, `doppel-station` select, save, back and death (section 7); the write trace is
clean in both sessions (sram_trace.classify, every store).

**The castle's copy.** In the castle the other set is kept in `struct Dg` (EWRAM 0x0203F2F0, below), read from his
record once per boot (`aria_dg_boot`, from `crossing.c` aria_player_init: an arrival, a Continue, a resume; before
Aria's own player init and before mode 4 computes his stats at 0x0800C6C8, VERIFIED by disassembling sub_0800C5D8).
At that boot the **worn set is also taken from the record**, each byte checked against what the castle's block owns:
the castle's own live slot holds the worn set as he left the castle, so without this a swap made on the station would
be undone in the castle and the two sets would hold one set twice (VERIFIED: mutation `take`, section 7). Only the six
worn bytes and the status: everything else of the block is the slot's as before (the castle still takes only HP and
MP from his record, `soma_native_apply`; section 9).

## 4. The castle (Aria's engine; `src/aria/doppel.c`, `doppel.s`)

**Aria's SELECT in play** (read: cvaos `code_0800B700.c` GameModeInGameUpdate, sub-state 1; the vanilla bytes
disassembled with `.tools`' objdump). Once a frame may pause (gEwramData+0xA074 bit 1): `newInput & SELECT` and a
non-zero map pointer (gEwramData+0x88) call sub_0801093C and the map sub_08011338; else START with Soma calls the menu.
The test is at 0x0800C1E6-0x0800C1EF. Patch `doppel-select` replaces 0x0800C1E8-0x0800C1EF (8 bytes, a long jump
through r0, which is dead there) with `aria_dg_select_hook`: no SELECT goes on to the START test as vanilla; with
SELECT, `aria_dg_select` answers 0 (vanilla's map test at 0x0800C1F0) or 1 (swapped; the frame's case ends at 0x0800C592
as after the map). Guard 10 bytes, to the resume instruction. Only in images with the hero units (`"define":
"AOF_HERO_UNITS"`): the sets live in his kernel record.

**What a swap does in Aria.** Aria does not recompute his stats every frame: writing the weapon, armour or yellow
soul byte in play changed neither ATK, DEF nor STR..LCK (VERIFIED: `tools/spikes/doppelganger/castle_probe.py stats`).
Its own equips run, after the byte: sub_0804AD9C (the stats from the base and what he wears, then ATK and DEF; mode 4's
init calls it too), sub_080321C4 (the yellow soul's flags cleared and its entity deleted; called when a soul is
replaced) and sub_08031FC4(yellow, 1) (the yellow soul's entity made and run once). Read: sub_080499B4 (the soul
page's equip) and sub_0804B26C (an equipment change). The swap writes the six bytes and runs those three, so his
figures after a swap are Aria's own for that set: VERIFIED, `doppel-castle` select (the figures after SELECT equal
those Aria computed when its own menu equipped the same set). A guardian soul active when its byte changes ends by
itself the next frame (VERIFIED: castle_probe `blue`, the Giant Bat's entities cleared); the weapon's swing entity ends
when the equipped weapon changes (read, sub_080221CC). **The weapon's graphics** are loaded by each swing from the
weapon then worn (sub_080221CC: the weapon record's +0x12 against lastUsedWeapon, gEwramData+0x131C0), so a swap needs
nothing for them: VERIFIED, `doppel-castle` select (a swing after the swap to B loads B's graphics id 0x0A, after the
swap back A's 0x04, each equal to the record's +0x12 read from the vanilla ROM). **Ability souls** are not part of a
set and Aria's equips do not touch them (read: sub_080499B4 and sub_0804B26C write only the slot's byte and run the
three routines above); the swap leaves the ability souls owned and switched as they are, in both worlds (the station
runs `soma_hero_abilities` after a swap, as his menu does, which changes nothing when no ability byte changed).

**The soul page** (read: the menu's page machine 0x08047764; init table 0x085254C0, update table 0x085254DC, entry 0
SOULSET: init sub_08048D84, update sub_08048EA4). The update's state byte (page +0xB) is 1 on the slot column, where
A opens the list, B leaves, UP and DOWN move the carousel and nothing reads LEFT or RIGHT. Patches
`doppel-soulset-init` and `doppel-soulset-update` put wrappers in the two table words: the update wrapper, on the slot
column with LEFT or RIGHT newly pressed and nothing that column takes, swaps and redraws as the page does (its UP and
DOWN redraw: sub_080493E8 names, sub_080494F8 the slot's list, sub_08049DB4 the description, sub_08049AAC the MP box;
its equip's stats panel: sub_0804679C(0x16, 2), sub_080466C8(0x16, 4), sub_080471E4(0x15, 8), sub_08049D98), then
runs Aria's update, for which the press is nothing. VERIFIED: `doppel-castle` page (the panel's ATT digits equal his
figure after RIGHT).

**The mark.** "A" and "B" drawn with Aria's large font (glyphs 0x0850A136, widths 0x080E2B4C) into BG0 tiles
0x1F8-0x1FB (VRAM 0x06007F00-0x06007F7F) at BG0 cells (16, 0..1) and (18, 0..1), on the title band's plain part (the
title's sprites end at x 81: measured, OAM 0-2 at x 25-80; cells 8-14 of BG1's row 0 are its ornament, 15 on plain).
Rows 3 (white) and 7 (grey) are Aria's own text rows (index 1 white, grey 20,20,20: read from palette RAM). Why those
tiles: no page of Aria's menu names BG0 tiles below 0x300 (VERIFIED: `castle_pages.py`, the main page, SOULSET, its
list, EQUIP and its list, ITEM USE, ABILITY), BG1 names none above 245, and closing the menu does not put back VRAM a
room leaves unused (VERIFIED: `castle_restore.py`, rooms 0x8001 and 0x8003: junk written into 0x06002000-0x06003FFF
and 0x06007E00-0x06007FFF while the menu was up was still there after it closed, and the rooms held zeros there). A
room whose tiles are there gets them back with the rest of its tiles on closing (INFERRED: Aria reloads a room's tiles
whole on closing; the measured rooms had 117 of 512 rows of 0x06004000-0x06007FFF left with the junk, the rest
reloaded). The main page draws over the mark's cells when it is shown (VERIFIED: screenshot after B).

**Images without the hero units** take none of it: the three patches carry `"define": "AOF_HERO_UNITS"` and
`aria_dg_boot` does nothing there, so Aria's own path is as before (VERIFIED: `aria-vanilla-path`, which compares EWRAM
with vanilla's, failed on the first suite run when the boot still wrote its RAM there, and passes since).

**RAM** (EWRAM, Aria; inside 0x0203F000-0x0203F7FF, which vanilla Aria never uses, `m1-aria-track.md` 12.4, zeroed at
every boot): 0x0203F2F0-0x0203F2FF `struct Dg`: +0 0xD6 once read this boot, +1 Soma is the hero of this boot, +2 the
set he wears, +3..+8 the other set, +9 SELECT swaps, +A UP+SELECT maps, +B page swaps, +C bytes emptied, +D 1 the
record carried the sets (2: and the worn set was taken from it).

## 5. The station (Fusion's engine; `src/soma/doppel.c`, calls in `soma.c` and `amenu.c`)

- **SELECT** (`soma.c` soma_update, the frame SELECT is newly pressed while he is the hero): `soma_dg_select(held)`.
  UP alone held: `soma_select_pause`, Fusion's map as before. Otherwise a swap when Fusion would take a pause
  (mf `process_pause_press.c` ProcessPauseButtonPress's refusals, read: gPreventMovementTimer, gCurrentPowerBomb
  animating or placed, gDisablePauseFlag, poses 0x20-0x22, 0x34-0x37, 0x3B, 0x3D, 0x3E) in sub-mode 2 and while he is
  not dying (`life.c` +0x28). One line changed in `soma_update`.
- **The swap** on REC (his record buffer, `hero.c`): the six worn bytes and the status area exchanged, each byte
  checked against what his record owns; a record without the mark first gets one (B empty); a guardian soul that was
  out is turned off when the blue soul changes (`combat.c` struct Guard +0); then `soma_hero_rec_commit`,
  `sc_resolve` and `soma_hero_abilities`, which is what his menu does when it closes after a change. VERIFIED:
  `doppel-station` select (REC, the unit's weapon 0x03006040 and red soul 0x03006205, and the kernel's copy on the
  chip). Nothing when his record was not valid at the arrival (`SH.recValid`): the record is the sets' only place.
- **His SOULSET** (`amenu.c`): LEFT or RIGHT on the slot column calls `soma_dg_menu_swap`; the page redraws and the
  change is committed with the menu's others when it closes (`commit()`, `AM.changed`). The mark (`dg_mark`, called
  at the end of `draw_soul`) uses BG0 tiles 0x2F8-0x2FB, which no field of the page takes (its fields: 0x200-0x21D,
  0x240-0x29F, 0x2A0-0x2E1), at the castle's cells. Two edits of the existing paths: one `else if` in `input()`, one
  call in `draw_soul()`; the rest are new functions.
- **RAM** (IWRAM, Fusion): 0x03006798-0x030067A7 `struct Dg`: +0 SELECT swaps, +1 UP+SELECT maps, +2 page swaps,
  +3 bytes emptied, +4 SELECTs that swapped nothing; the rest unused. Taken from lane W's round-3 reserve
  (0x03006798-0x030067BF), which `m3-heroes.md` 6 lists as unused on the round-4 integration branch and on every
  round-4 lane's branch (VERIFIED: `git grep` of each branch's `src` and `docs`, 2026-11-19), inside the soma-in-fusion
  study's canary range (0x03005630-0x03007BFF, intact in vanilla). It was first 0x03006A00-0x03006A0F; that lies in
  the Soma unit's IWRAM code range (0x03006840-0x03006BFF, the heavy weapon's turn, commit 68b45fc in the integration
  branch), where it would have stopped the code's copy (made only over an all-zero range) or overwritten it.
  Moved before the merge.

## 6. What this lane took

| Kind | What | Where recorded |
|---|---|---|
| Patch site (Aria) | 0x0800C1E8, 8 B (guard 10), long jump through r0: `doppel-select`, define AOF_HERO_UNITS | `src/aria/patches.json` |
| Patch site (Aria) | 0x085254C0 and 0x085254DC, a word each (the menu's init and update table entries for SOULSET), define AOF_HERO_UNITS | `src/aria/patches.json` |
| RAM (Aria EWRAM) | 0x0203F2F0-0x0203F2FF | `src/aria/symbols.txt` `aria_dg`, `m3-heroes.md` 6 |
| RAM (Fusion IWRAM) | 0x03006798-0x030067A7 | `src/soma/doppel.c`, `m3-heroes.md` 6 |
| VRAM (Aria's menu) | BG0 tiles 0x1F8-0x1FB, BG0 map cells (16..18, 0..1) while SOULSET is shown | section 4 |
| VRAM (his menu) | BG0 tiles 0x2F8-0x2FB, the same cells | section 5 |
| Save | Soma's record, payload +0x190..+0x197 (record +0x1A0..+0x1A7); no chip row | section 3 |
| Patch site (Aria), round 5 | 0x0804A95C's and 0x0804AAF0's table words 0x085254C4 and 0x085254E0 (EQUIP's init and update); 0x08042E98, 8 B (guard 10), long jump through r3 (`doppel-hud`); all define AOF_HERO_UNITS | `src/aria/patches.json`, section 10 |
| VRAM (Aria, in play), round 5 | BG0 tile 0x38 of char base 0 (VRAM 0x06000700-0x0600071F) and BG0 cell (4, 3), while Soma is the hero and the HUD is shown | section 10.1 |
| VRAM (Aria's menu), round 5 | the mark's tiles and cells of section 4 on the EQUIP page too | section 10.2 |
| OBJ (his HUD), round 5 | OBJ tile 0x7A (the power-bomb counter's first digit tile) and OAM entry 5, while he is the hero | section 10.1 |
| VRAM (his menu), round 5 | the mark's tiles and cells of section 5 on his EQUIP page too | section 10.2 |
| RAM, round 5 | Fusion IWRAM 0x03006E40-0x03006E47 (the station mark's cache, `hud.c`; this lane's round-5 range); struct Dg +5 (station, EQUIP swaps) and +E (castle, EQUIP swaps), bytes the structs already held | section 10 |

## 7. Checks

`tools/emu_checks/doppel.py`, both on the demo image (`make demo`'s options), one tracer session each on a blank chip,
every frame judged by adventure_play's rules and every chip store by the ownership rules. Steps and mutations are in
the module's docstring.

| Check | Steps (all PASS, VERIFIED here) | Time |
|---|---|---|
| `doppel-castle` (and `doppel-castle-mars-demo`, the same on `make demo-mars`'s image) | page (mark, RIGHT to the empty B, the panel's ATT, B made with Aria's own lists, LEFT back with A's figures), select (SELECT to B with Aria's figures and a swing loading B's weapon graphics, SELECT back and A's, UP+SELECT Aria's map with nothing swapped, UP+RIGHT+SELECT a swap), save (the statue's record: B worn, status 0xD6 1 and A), death (the restore wears B, A the other) | about 38 s |
| `doppel-station` (and `doppel-station-mars-demo`, the same on `make demo-mars`'s image) | cross (the station's record: A worn, B in status), select (REC, the unit, the chip), map (Fusion's game mode 3), page (mark, RIGHT, after closing the unit and the chip hold A), save (the pad's checkpoint wears B), back (up into 00-04: the castle wears B, which only the station's record says), death (Aria's death in the castle: the restore on the station's pad wears B) | about 59 s |

Each mutation fails its check at its own step (VERIFIED, run here, `DOPPEL_MUTATE=NAME python3 tools/test_emu.py --out
build/doppelganger/mut-NAME CHECK`):

| Mutation | Define | First failing step |
|---|---|---|
| `page` | ARIA_MUT_DG_NO_PAGE | doppel-castle page |
| `stats` | ARIA_MUT_DG_NO_STATS | doppel-castle page (LEFT's figures), then select |
| `map` | ARIA_MUT_DG_SELECT_MAP | doppel-castle select |
| `keep` | ARIA_MUT_DG_NO_KEEP | doppel-castle save (status zeros), then death |
| `smap` | SOMA_MUT_DG_SELECT_MAP | doppel-station select |
| `spage` | SOMA_MUT_DG_NO_PAGE | doppel-station page |
| `commit` | SOMA_MUT_DG_NO_COMMIT | doppel-station select (the chip), then save and back |
| `take` | ARIA_MUT_DG_NO_TAKE | doppel-station back (the castle wears A with A also as the other set) |

What the checks compare with the games themselves, not with our own record: the castle's figures after a swap with
those Aria's own menu computed for the same set; the graphics a swing loads with Aria's weapon records; the map with Aria's and Fusion's own map modes; the panel's digits
with Aria's figure. The record layout and the station's unit state are compared with what this lane wrote (no vanilla
behaviour exists for them).

**Other checks changed**: `soma-menu` settle and `soma-mode`'s two visits to his old page (`samus_mode.py`) opened the
station's map with SELECT; they now press UP+SELECT (one line each).

Spikes (evidence, `tools/spikes/doppelganger/`): `castle_probe.py` (stats not recomputed per frame, the map pointer,
a guardian swapped while out, the SOULSET page's VRAM), `castle_pages.py` (the BG0 tiles each page names),
`castle_restore.py` (VRAM the menu's closing leaves). Outputs under `build/doppelganger/`.

## 8. State at the commit

- `doppel-castle` and `doppel-station` PASS; the eight mutations each FAIL at their own step (section 7). VERIFIED,
  run here.
- `make guards`: 336 guards ok, the three new ones among them (VERIFIED).
- The suite (`make test JOBS=10`), first run: 201 unit tests OK; 250 of 252 emulator checks PASS; FAIL
  `soma-weapon-gfx-mars-demo` (the known failure of `m8-soma-mode.md` 58.2, where code lands) and `aria-vanilla-path`
  (the boot's RAM written without the hero units; repaired, section 4).
  Second run, on this commit's code: 201 unit tests OK; 251 of 252 emulator checks PASS; FAIL only
  `soma-weapon-gfx-mars-demo`, the known failure (VERIFIED, `make test JOBS=10`).
- After it (the coordinating session asked that a swap be as complete as Aria's own equip): `doppel-castle` gained
  the swing's weapon graphics (section 4) and set B takes a weapon with graphics of its own; PASS, and `page`,
  `stats`, `map`, `keep` still fail at their own steps (VERIFIED, run here). No source changed, so the suite above
  stands for the code.
- **Moved before the merge** (the coordinating session, 2026-11-19): `struct Dg` from 0x03006A00 to 0x03006798
  (section 5; the heavy weapon's IWRAM code, 0x03006840-0x03006BFF on the integration branch, holds the old place).
  The checks gained `-mars-demo` variants. On this branch: `doppel-castle`, `doppel-station` and both `-mars-demo`
  variants PASS, and the station's counters read at 0x03006798 (`select`: one swap) on both bases; the mutations
  `page` (castle), `smap` and `commit` (station) fail the `-mars-demo` variants at their own steps (VERIFIED, run
  here). On a trial merge into `claude/r4-integration-d11520` (878c53b; a scratch worktree, not committed; the only
  conflicts are rows both sides added to `m3-heroes.md` 6 and `tools/README.md`, kept both): the four doppel checks,
  `soma-weapon-gfx` and `soma-weapon-gfx-mars-demo` PASS (VERIFIED, run there). The suite on this branch with the
  move: 201 unit tests OK; 253 of 254 emulator checks PASS, FAIL only the known `soma-weapon-gfx-mars-demo`
  (VERIFIED, `make test JOBS=10`).
- Nobody has played it.

## 9. Open, and for the lead

- **EQUIP's LEFT and RIGHT.** Built on the soul page only (the directive's Reading). With a set now his weapon, armour
  and accessory too, switching on the EQUIP page as well (and its mark) would be one more table word in the castle and
  one `else if` on the station. For the lead. **Answered** (the lead, 2026-11-20: "doppelganger should be switchable
  from the equip menu as well as the soul menu"): built, section 10.2.
- **The castle takes only part of his record.** At a castle arrival only HP, MP (as before) and now the six worn bytes
  and the sets come from his record; whatever else the station changed in his block (souls and items picked up there,
  experience, levels, items used, abilities switched) is not taken back (`crossing.c` soma_native_apply; its comment,
  "the station changes nothing else of his", is older than the station's pickups, menu and experience). A byte of a
  set that names something only the station gave him comes back empty in the castle. Not this lane's to change; the
  integration's or the lead's.
- **An item in both sets.** Aria's counts include what he wears (`m9-soma-menu.md` 4), so one Short Sword can be in
  both sets; Dawn of Sorrow's rule was not looked up. ASSUMED acceptable for now.
- **No feedback in play** but Aria's equip sound 0xF4 (castle and station). Dawn of Sorrow's own feedback was not
  looked up. **Since round 5** the letter of the set he wears stands beside the HUD in both worlds (section 10.1).
- **Not run on hardware**; mGBA 0.10.5 only. The castle rooms of section 4's VRAM measurement are two.

## 10. Round 5, lane M2: the lead's notes of 2026-11-20

The lead played round 4's image and wrote (`00-lead-directives.md`, 2026-11-20): "We need an on-screen indicator of
which Doppelganger loadout is selected (A or B)" and "doppelganger should be switchable from the equip menu as well as
the soul menu". Check `soma-menu-r5` (station) and `doppel-castle-r5` (castle), `tools/emu_checks/soma_menu_r5.py`.
VERIFIED unless marked; addresses vanilla.

### 10.1 The mark beside the HUD

**No convention to copy.** Aria has no equipment sets, so its data holds no mark for one: its HUD sheet (OBJ tiles
0x80-0x8F, 0xA0-0xAF, 0xC0-0xCF, 0xE0-0xEF in play) has the digits, "-", "+", POISON, CURSE, GUARD, STONE and
LEVEL UP, and no "A" or "B" (VERIFIED: the tiles dumped in play in 00-00 and looked at). Dawn of Sorrow is not in the
project's data. So, as the brief says, the mark is small, and **this is what was chosen** (for the lead to judge in
play):

- **On the station**: the letter of the set he wears ("A" or "B", nothing for the other), in the lettering of his HUD's
  "HP" and "MP" (5 x 7 glyphs drawn for this project, Fusion's label colours with their outline: `hud.c`), one 8 x 8
  OBJ right of the MP counter at (0x55, 6), where Samus's power-bomb counter stands (his HUD keeps it off), centred on
  the counters' height. Seen: `build/test/soma-menu-r5/S-2-hud-B.png` (a yellow "B" after "MP 80").
- **In the castle**: the same letter in **Aria's own small menu font** (its "A" and "B" are 5 x 7; glyphs 0x08509876,
  widths 0x080E2EC0), in the HUD's palette row 13 (the row's lightest colour, white, edged in its darkest), in one
  BG0 cell under the left end of the HUD's bars: cell (4, 3), shown at x 32-39, y 18-25 (BG0 is scrolled up 6 px).
  Seen: `build/test/doppel-castle-r5/C-2-hud-B.png`.

**Where on the station.** OBJ tile 0x7A is the power-bomb counter's first digit tile (mf `hud.c` HudDrawOam: the
counter is 16 x 16 at (0x54, 2) on tiles 0x5A-0x5B over 0x7A-0x7B, read); nothing writes it while he is the hero (his
HUD draws none of the counter; HudUpdateGfx writes only 0x58 and 0x5A's top row and the minimap, read), and
HudDrawPowerBombs writes 0x7A-0x7B again whenever its digit cache (gPowerBombDigits, 0x030008D3) differs, so on the
way back to Samus the cache is emptied with the others and Fusion redraws her counter itself (INFERRED from mf
`hud.c`; not run: no swap back to Samus within one boot exists yet, `m3-heroes.md` 1). The glyph is drawn only when
it is not already there (the set, the label colours and the xor of the tile's words as drawn are kept at IWRAM
0x03006E40-0x03006E47): `put_glyph` costs as much as one of his labels, so an ordinary frame adds the tile's eight
reads and an OAM entry, not a fifth glyph after his four label letters. The HUD's OAM grows from five
entries to six (`gNextOamSlot` 6; his body and the rest follow, as they follow the HUD's entries now).

**Where in the castle, measured** (spike `tools/spikes/soma-menu/castle_bg0.py`: the soma-combat lab, New as Soma,
ten castle arrivals, Aria's map and pause menu):

| Where | BG0CNT | What BG0 names | Pixels in char base 0 tiles 0-0x1FF |
|---|---|---|---|
| Nine ordinary rooms (00-00, 09-24, 06-34, 04-15, 01-13, 02-13, 10-07, 07-38, 00-29) | 0x1C00 (char base 0, screen block 28); BG1-3 0x1D49, 0x1E4A, 0x1F4B (char base 2) | the HUD's tiles 0x208-0x24C only: rows 0-3 columns 0-12 (rows 1-2 full, rows 0 and 3 five cells: the HP box's tassel 0-3 and the frame's right end), row 4 columns 0-3 | none |
| 03-23 as the hand-over left it | 0x1C09; mode 1, BG2 alone (0x5E82, char base 0) | (BG0 off) | all |
| Aria's map (UP+SELECT) | 0x1C40 | tiles 1-0x37, 0x3E-0x27F, 0x325, 0x32E, 0x330-0x331 | one (0x109) |
| Aria's pause menu | 0x1C04 (char base 1); BG1 0x1D00 (char base 0) | (its own) | 0x00-0xFE (BG1's art), left there on closing |

The frame grows to the right as the bars do (14 columns after the map in 00-00: its right end moved one cell), so
the mark is put at the left, under the bars' left cap, which no frame width reaches. Its tile is 0x38 (VRAM
0x06000700): in play nothing else names it, the map does not name 0x38-0x3D, and the menu's art there is replaced as
soon as play draws the mark again. So the mark is drawn only while BG0CNT is exactly 0x1C00, BG0 is on, no other layer
shown uses char base 0, and the HP display is not hidden (gEwramData+0x42C bit 5, which Aria's own draw tests); the
tile is written again whenever it differs, and the cell is emptied when he is not the hero (Samus, Julius) or the
place is not play. A cell or tile kept in the BG0 map across 60 frames of play stayed as written (VERIFIED: written by
the tracer in 00-00 and read back; Aria keeps no copy of BG0's map that it copies over VRAM).

**The hook.** Aria has no per-frame hook of the Aria unit in play. The HP display entity's draw (sub_08042E98, the
entity's +4, every frame in play; the Samus unit's `sm_hud_draw` calls it too, so its pointer is left alone) is entered
through a long jump over its first 8 bytes (patch `doppel-hud`, through r3, free at the entry): `aria_dg_hud_hook`
(`doppel.s`) re-does them, calls `aria_dg_hud` (`doppel.c`) and resumes at 0x08042EA0. The glyph is built each frame
from the font's bytes by bit operations (7 rows) and compared with the tile, which is written only when it differs;
no RAM of its own.

### 10.2 The EQUIP page

**Castle.** Aria's EQUIP update (sub_0804AAF0, read) on its slot column (page +0xA 2; 0xA is the list) reads only A, B,
UP and DOWN, as SOULSET's does. Patches `doppel-equip-init` and `doppel-equip-update` put wrappers in the menu's table
entries 1 (0x085254C4, 0x085254E0): the init draws the mark of section 4 (its tiles and cells are free on EQUIP too:
section 4's measurement covered EQUIP; seen in `C-4-equip-B.png`, "A B" over the stats panel); the update, on the
slot column with LEFT or RIGHT newly pressed and nothing that column takes, swaps the sets and redraws the page as
Aria's own equip redraws it on leaving the list (sub_0804AFD4, read: the slots' names sub_08049F34, the description
sub_0804A00C, the slots' icons sub_0804A0B4, ATT DEF sub_0804679C(0x16, 2) and STR CON INT LCK sub_080466C8(0x16, 5)),
with the slot's list rebuilt as its UP and DOWN rebuild it (the list's cursor, top and choice cleared, sub_0804A2A4
and sub_080462F0), the mark, and Aria's equip sound 0xF4. VERIFIED: `doppel-castle-r5` equip (the worn bytes A's
again, the panel's ATT his figure as Aria's stats routine computed it, the mark's rows exchanged; `C-5-equip-A.png`
shows the Knife, Casual Clothes and its icons).

**Station.** His EQUIP (`amenu.c`): LEFT or RIGHT on the slot column calls `soma_dg_equip_swap` (`doppel.c`, the same
swap, counted at struct Dg +5) and the page redraws, its change committed with the menu's others on closing; the
mark (`dg_mark`) is drawn on EQUIP too, in the tiles of section 5 (EQUIP's own fields end at 0x2E7). VERIFIED:
`soma-menu-r5` equip (`S-3-equip-B.png`, `S-4-equip-A.png`).

### 10.3 Checks and mutations

`soma-menu-r5` (station, the playtest image, MARS base) steps hud, select, equip (and rotten, rune: `m9-soma-menu.md`
9); `doppel-castle-r5` (castle, the demo image) steps hud, select (with Aria's map), equip. Steps and mutations are in
the module's docstring and `tools/README.md`. Each mutation fails its check at its own step (VERIFIED, run here,
`SOMA_MENU_R5_MUTATE=NAME python3 tools/test_emu.py --out build/m2-mut/NAME CHECK`):

| Mutation | Define | Fails |
|---|---|---|
| `shud` | SOMA_MUT_DG_NO_HUD | soma-menu-r5 hud, select (no OAM entry 5, no letter) |
| `sequip` | SOMA_MUT_DG_NO_EQUIP | soma-menu-r5 equip (no mark, RIGHT swaps nothing) |
| `hud` | ARIA_MUT_DG_NO_HUD | doppel-castle-r5 hud, select, and equip's last look at the HUD (cell (4, 3) empty) |
| `equip` | ARIA_MUT_DG_NO_EQUIP | doppel-castle-r5 equip (no mark, RIGHT swaps nothing, so the HUD still says "B") |

What the checks compare with the games themselves: the castle letter's pixels with Aria's small font read from the
image and the HUD row's colours from palette RAM; the castle EQUIP's ATT with the figure Aria's stats routine computed.
The station letter, its place and the mark's cells are compared with what this lane drew (no vanilla mark exists).

### 10.4 Not done, and for the lead

- **The look is this lane's choice** (no convention exists in Aria's data): a single letter, the worn set's, beside
  each HUD. A two-letter "A B" with the worn one lit (as the menu pages show it) would fit in the same places; for the
  lead to say after playing.
- **The castle's special rooms not measured**: the mark is drawn only where the registers say play's HUD layout
  holds (section 10.1); a room with its own BG0 use under BG0CNT 0x1C00 (a dialogue box, a boss scene) was not
  looked at beyond the ten rooms. ASSUMED fine where the HUD itself is shown.
- **Not run on hardware**; mGBA 0.10.5 only. Nobody has played it.

### 10.5 State at the commit

Both checks PASS and the four mutations fail at their own steps (10.3); the suite as `m9-soma-menu.md` 9.8 says (282
checks with these two; the only failures a load timeout passing alone and lane O's and the boss bot's frame-phase
checks, now pinned or replaced, 9.6 there). `make samus-mode` fe1be2da3f34a5ea708c9eb5288b86b060c6277c, `make demo`
7f11ca721c19adfd431782e789854589d9bce395. Nobody has played it.
