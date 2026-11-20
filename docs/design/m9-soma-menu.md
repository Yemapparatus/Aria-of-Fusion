# M9: Soma's menu on the station, in Aria's look

The lead's decisions (`00-lead-directives.md`, 2026-11-19): a menu for Soma "as similar to the Aria menu as possible",
smooth to control, since the mode swaps souls all the time; it comes before the other open work. While Soma is the
hero **START opens his menu and SELECT the station's map** (Aria's own buttons); the first version has **Aria's main
page (his status) and SOULSET, EQUIP, ITEM USE and ABILITY**, played when all five are there. SLEEP, CONFIG and ENEMY
are left out. It replaces the text page of `m8-soma-mode.md` 13, 21 and 22 (R on the map, MARS bases only).

Claims are tagged VERIFIED (measured or read here, how said), INFERRED or ASSUMED.

## 1. Aria's menu as the player sees it

Spike `tools/spikes/soma-menu/aria_menu.py` (the soma-combat lab: New as Soma, a castle room, souls given, a key
script, a screenshot after each step; `build/soma-combat/aria-menu/`). VERIFIED by those screenshots:

- **START** opens the main page: on the right his status (portrait, name, Lv, HP and MP with bars, STR CON INT LCK,
  ATT DEF, TIME, RATE, GOLD, EXP and NEXT, STATUS); on the left the list SOULSET, EQUIP, ITEM USE, ABILITY, SLEEP,
  CONFIG, ENEMY with a hand cursor; a help line for the entry under the cursor at the bottom ("Change spirit's
  equipment.").
- **SOULSET** (A on it): top left the three slots, red, blue and yellow, each an icon and the equipped soul's name;
  right a stats panel (ATT DEF STR CON INT LCK, STATUS) that shows before -> after while a soul is chosen; the middle
  band lists the owned souls of the slot's kind in two columns with a count each ("---" for none); the bottom box the
  soul's description and, for a red soul, its MP cost ("12 USE"). A on a slot moves the hand into the list; UP and DOWN,
  LEFT and RIGHT move it over the two columns, the description following it; A equips, B goes back.
- **EQUIP**: the same frame with HAND, BODY and ACCESSORY; the list of what he holds with counts; ATT DEF and the
  stats before -> after; the item's description below ("Cheap pocketknife.", "Do not equip item." for "---").
- **SELECT** opens the castle map (Aria's own map screen).

Aria's internals (graphics, font, layout, controls and timing, sounds): section 3, from the survey.

## 2. Built: the plumbing on the station (2026-11-19)

`src/soma/amenu.c`, patches `soma-menu-press` and `soma-menu-screen` (`src/soma/patches.json`), stubs in
`src/soma/orig.s`. VERIFIED unless marked.

- **Fusion's pause, read** (mf `in_game.c`, `process_pause_press.c`, `agbmain.c`, `menus/pause_screen.c`): in play the
  pause button (`gButtonAssignments.pause`, RAM 0x03001456, START) goes to `ProcessPauseButtonPress` (0x08068870), which
  refuses it on pads, while saving or dying and the like, else starts the fade; the room fades, and the main loop runs
  game mode MAP_SCREEN with `gPauseScreenFlag` 2, whose handler `PauseScreenHandler` (0x080765F8) is the map.
  `PauseScreenInit` copies the first 16 KiB of OBJ VRAM to `gSpriteGfxBackup` (EWRAM 0x0201C000) and takes
  `gNonGameplayRam` (0x03001484, 1344 B; in play the clipdata and haze code); an ordinary unpause keeps the flag at 2,
  and the in-game init (`InitAndLoadGenerics`) copies the sprite graphics back and reloads the room.
- **His route**: while Soma is the hero, `soma_pause_press` runs in place of `ProcessPauseButtonPress` and, when it
  accepts the pause for Soma with START, marks the next MAP_SCREEN as his menu; `soma_pause_screen` runs in place of
  `PauseScreenHandler` and is his menu when marked, Fusion's map otherwise. SELECT: `soma_update` tests the key it has
  already read and calls `soma_select_pause`, which does what `InGameHandler` does for the pause button (the press
  accepted by `ProcessPauseButtonPress`, sub-mode 3, flag 2) while play is on (sub-mode 2). Fusion's pause button is
  not changed: its map screen closes on that button too (`pause_screen.c`), so SELECT added to it would close MARS's
  map, where SELECT changes the map. A first version that added SELECT to the button every frame from `soma_update`
  failed `soma-weapon-gfx-mars-demo`; it passed with that call removed and passes with the key test (VERIFIED). The
  reading first written here, that the call's cycles cost a frame, is not the cause: the session of the BOX and
  Mega-X fixes found by A/B builds that the check follows where code lands in the unit (it passes because the station
  happens to lag on the swing's first frame, which lines its picture up with Aria's; an unused function linked in, with
  no cost per frame, flips it), `m8-soma-mode.md` 58.2. So any change to the unit's code can flip it. His menu backs up the sprite
  graphics as `PauseScreenInit` does, puts its own V-blank in `gVBlankCallback`, fades in from black and out to black
  (BLDY), and leaves as the ordinary unpause does. Both entries are the same bytes on vanilla, mars and mars-demo
  (`tools/spikes/soma-life/dis.py`): one guard each.
- **RAM**: `struct Am` at 0x03006780-0x0300678B (lane W's unused round-3 reserve; `m3-heroes.md` 6); the pages' working
  state in `gNonGameplayRam` while the menu is up. That IWRAM is not cleared at boot, so the flag that opens his menu
  counts only with the value 0xA5, and the menu takes the screen only while Soma is the hero
  and `gPauseScreenFlag` is 2 (MAP_SCREEN also runs a new file's intro, flag 1, and the story's map stops, 3 and 4).
  Without the magic value the first suite run failed 75 checks (every Samus-in-Aria one and `heroes`); `samus-life`
  failed alone too and passed with the guard alone (VERIFIED). Which leftover did it (the then-saved pause button
  handed to Samus, or his menu run in a MAP_SCREEN he did not ask for) was not isolated (INFERRED: one of the two).
- **The unit's region** grew from 64 to 256 KiB (`layout.json` `soma_unit` 0x09810000-0x0984FFFF, `soma_in_fusion` now
  from 0x09850000; nothing was placed there): the unit was 53 548 bytes before the menu.
- **Seen** (spike `tools/spikes/soma-menu/shell.py`, the playtest image, Main Deck room 8): START shows his screen (a
  placeholder panel), B returns to play; SELECT shows MARS's map, B returns; the room is drawn whole after both and he
  walks (288 -> 462 in 30 frames). Samus's START is untouched (the mark needs Soma).

## 3. Aria's menu inside (the survey)

A survey of vanilla Aria (USA) by a subagent of this session, 2026-11-19: read in `ref/cvaos`, decoded from the ROM
and measured in the soma-combat lab. Its spikes are `tools/spikes/soma-menu/aria_menu_probe.py`,
`aria_menu_controls.py`, `aria_menu_extra.py`, `decode_layers.py` and `verify_sources.py`, with outputs under
`build/soma-menu/` (`aria-menu-survey.md` holds the full write-up, git-ignored). VERIFIED there unless marked;
addresses are vanilla Aria.

**Entering and leaving.** START in play calls 0x080473F4; the page machine is 0x08047764 (sub-state at EWRAM 0x65;
init and update tables 0x085254C0 and 0x085254DC). The screen is black at once, then about 5 black loading frames and
a fade in over 6 frames (BLDY 16, 13, 10, 7, 4, 1, 0: brightness down on every layer, 3/16 a frame). A page change
fades out over 6-7 frames, loads 2-4, fades in over 6. Closing fades out over 6 and play shows at once. The main page's
cursor starts on SOULSET every time. Aria saves no VRAM: it reloads what the room needs from ROM; the palettes come
back exactly.

**Layers.** DISPCNT 0x1300 (BG0, BG1, OBJ; 2D OBJ mapping), BG0CNT 0x1C04 (char base 1, screen block 28), BG1CNT
0x1D00 (char base 0, screen block 29), both priority 0 (BG0 over BG1), no scroll. BG1 holds each page's static art,
BG0 everything that changes, OBJ the hand, the page titles, SOULSET's orbs and brackets, and item icons.

| Data | Source (vanilla) | Format | Destination |
|---|---|---|---|
| BG1 tiles | GFX record 0x0815E02C (data at its +4) | BIOS LZ77, 0x2004 bytes, the first 4 a header | 0x06000000 |
| BG0 art (digits 0x300-0x309, blank 0x30D, labels, bars, arrows) | GFX record 0x0827B200 | the same | 0x0600A000 (BG0 tiles 0x300-0x3FF) |
| BG1 block set (4 x 4 tiles a block) | 0x085F51A8 | LZ77: a 4-byte header, then 115 blocks of 16 map entries | |
| BG1 page maps | records 0x0815E940 main, 0x0815E790 SOULSET, 0x0815E8B0 EQUIP, 0x0815E820 ITEM USE, 0x0815E700 ABILITY | u8 width, u8 height (screens), u16 flags, +4 the block set, +0xC a pointer to 8 x 8 u16 blocks (number + 1; bit 14 h-flip, bit 15 v-flip; 0 empty) | screen block 29 |
| BG palette rows 0-15 | record 0x080E5C20 | +4, 32 bytes a row | BG palette |
| OBJ sheet (128 x 128 px) | GFX record 0x082052D8 | LZ77, 0x2000 bytes | OBJ tile 16 on, 16 tiles a row of the 32-tile 2D map |
| OBJ palettes | record 0x0820C2C0 | rows 2, 3, 4, 1, 0 | OBJ rows 10-14 |

BG palette rows: 0 the portrait; 3 white (text, digits); 4 MP bar; 6 gold; 7 grey (unselected main-page labels); 8 red
and 9 blue (selected red and blue soul names; a stat that falls or rises); 11 ON/OFF and the scroll arrows; 12-13
SOULSET's swirl panel.

**Text.** Two 1bpp proportional fonts, index = character - 0x20: large, 12-px lines (glyphs 0x0850A136, 14 bytes
each; widths 0x080E2B4C, 4 bytes: bits to drop on the left, width) for help lines and descriptions; small, 8-px lines
(glyphs 0x08509876, 10 bytes; widths 0x080E2EC0) for names. Aria draws into a canvas of BG0 tiles (from 0x200 at
0x06008000) with colour index 1 and lets the BG0 map entry's palette row give the colour. Strings: table 0x08506B38,
`01 00` then the text to 0x0A, 0x06 a newline, 0x0B-0x0E the player's button for an action. Numbers are digit tiles
(0x300 + d), right-aligned; the level uses two-row digits (0x310 + d over 0x320 + d).

| Kind | Name | Description |
|---|---|---|
| Item n | 0x5B + n | 0x15C + n |
| Weapon n | 0x7B + n | 0x17C + n |
| Armour n, accessory 0x19 + n | 0xB6 + n | 0x1B7 + n |
| Red soul byte b | 0xE2 + b | 0x1E3 + b |
| Blue soul byte b | 0x11A + b | 0x21B + b |
| Yellow soul byte b | 0x132 + b | 0x233 + b |
| Ability soul n | 0x156 + n | 0x257 + n |

Also "---" 0x34F, "Do not equip item." 0x350, the main page's help lines 0x362 + entry.

**Controls.** A held key fires at once, then after 32 frames, then every 6 (measured). Main page: UP and DOWN wrap; A
opens; B closes; nothing else acts (START does not close). SOULSET and EQUIP slot columns wrap; the two-column lists do
not wrap: LEFT and RIGHT switch column, UP and DOWN move a row (scrolling at the edges), L and R page by 4 rows; A
equips (or empties with "---"), B goes back. ABILITY: six fixed entries, A toggles an owned soul. Sounds: move 0xF1,
open 0xF3, back 0xF0, equip or toggle 0xF4, a Potion 0xF8, refused 0xEF. The hand is OBJ tile 30 (palette 13) at
the anchor (tx * 8 + 6, ty * 8 + 3) + (-15 + w, -10), w swinging -4 to +4 over 32 frames.

**Data.** A soul's count is the sum of two nibbles (red +0xC0 and +0xDC, blue +0xF8 and +0x105, yellow +0x112 and
+0x124, ability +0x136). The stats shown are ATT DEF STR CON INT LCK; the preview writes the candidate, recomputes and
compares (rises in palette 9, falls in 8). MP USE: red soul byte b, s16 at 0x080E1598 + 16 b + 6; blue, u8 at
0x080E192C + 12 b + 4.

**Not surveyed:** SLEEP, CONFIG and ENEMY (left out by the lead); the item-icon system (decoded later, section 7); the four-entry
soul lists Aria shows first in SOULSET (empty in the lab; their writer not traced).

## 4. Built: the five pages (2026-11-19)

`src/soma/amenu.c` (about 1100 lines), symbols `soma_am_*` in `src/soma/symbols.txt`, `souls.c` `souls_yellow_stat`
(the stat a given yellow soul adds, for the preview) and `sound.c` `soma_snd_menu`. Check `soma-menu`; spike
`tools/spikes/soma-menu/pages.py` (every page, a screenshot a step, `build/soma-menu/pages/`). VERIFIED by those unless
marked.

- **Drawn from Aria's ROM in the image at run time**, nothing copied into the repository: on opening, the OBJ sheet,
  BG1's tiles and BG0's art are unpacked with the BIOS's LZ77 (into the free 0x0600C000 first, behind their 4-byte
  headers) and copied to where Aria puts them; the palettes from Aria's records; each page's BG1 map rebuilt from its
  record and the block set (kept unpacked at 0x0600C000 while the menu is up). The pointers inside Aria's records are
  relocated in the image (checked: each record's +4 points into Aria's region), so they are followed as they are. The
  page records' +0xC is a pointer to the block map, not the map (the first try drew the blocks in the wrong places).
- **Text**: Aria's two fonts drawn here by its rule (each glyph's set pixels colour index 1, the BG0 map entry's row
  the colour) into fields of BG0 tiles 0x200-0x2FF (one field per name, list entry and description; Aria's own canvas
  overlaps its art at 0x300 and is reloaded per page, which these fields need not be). Strings, descriptions and the
  button pictures of 0x0B-0x0E (ABILITY's "Backdash by pressing (L).") as Aria. Numbers, bars (tile 0x330 + 8 - the
  pixels filled: read in the art), the level's two-row digits, the labels and arrows are Aria's BG0 art tiles at
  Aria's cells.
- **Pages** as Aria's (section 3's layout): the main page (portrait, name, level, HP and MP with bars, STR CON INT LCK,
  ATT DEF, STATUS GOOD, TIME, GOLD, EXP and NEXT, the four entries, the help line); SOULSET (the three slots, the
  carousel of orbs, the selected slot's name in its colour, the stats before and after with Aria's arrows and colours,
  the two-column list with counts and scroll arrows, the description, the MP USE box); EQUIP (the slot header, the
  three names, ATT DEF STR CON INT LCK before and after, the list, the description); ITEM USE (HP and MP with bars,
  the list, the description); ABILITY (six names, ON/OFF, the description). The OBJ titles, the hand (Aria's swing),
  the orbs (affine at 3/4 and 1/2) and the bracket and line are placed as Aria's OAM was measured.
- **Controls** as section 3 (A held key: at once, after 32 frames, every 6; Aria's list moves, L and R by pages; the
  main page wraps over its four entries; B closes it and START does nothing in it, as Aria's (so `soma-moves`' unpause
  trial now closes the station's pause with B, as its Aria half does); Aria's sounds 0xF1, 0xF3, 0xF0, 0xF4, 0xF8,
  0xEF), and the timings: 5 black
  frames and a fade in of 3/16 a frame on opening, a fade out, 2-4 frames and a fade in between pages, a fade out on
  closing.
- **His record**: what he equips, uses and switches is written to his record at once (Aria's player block in REC) and,
  on closing, committed as his old page did (`hero.c` `soma_hero_rec_commit`, `combat.c` `sc_resolve`, `hero.c`
  `soma_hero_abilities`): the unit takes the weapon and red soul at once (VERIFIED by `soma-menu` close). A soul's count
  is the sum of its two nibbles (Aria's rule; the old page read one). The figures are the station's own (`combat.c`
  `sc_bal`'s rule with the yellow stat soul: ATT = STR + the equipment's ATK, DEF = CON / 2 + its DEF), so what the
  page shows is what the station uses; the preview computes them for the candidate. Equipment counts include what he
  wears (Aria's `sub_0804AED4` only keeps its recent-items list: read), so equipping changes only the slot's byte; "---"
  takes it off (0xFF), as Aria; the station swings the Knife without a weapon (`combat.c` `sc_resolve`).
- **The room afterwards**: after a pause of either kind has settled, his menu leaves OBJ VRAM's first 16 KiB and the
  BG palette as they were (the room's animated row 1 aside) and BG VRAM changed only in the scratch areas his menu and
  Fusion's map use (VERIFIED, `soma-menu` room). The music plays lowered meanwhile and comes back with the in-game fade
  in (`color_fading.c`, read), as after Fusion's map.
- **Not as Aria** (open): RATE is blank (the castle's map is not in his record: section 7); the red orb's
  flame frames are not flipped as Aria's; the carousel's turn is 8 frames of straight movement (Aria's path not
  measured); the yellow slot's line is INFERRED from the red and blue ones; Aria's four recently used souls are not
  listed first in SOULSET (built since: 6); SLEEP, CONFIG and ENEMY are left out (the lead). The old text page (R on
  the station's map, `menu.c`) is retired (the lead: 8).

## 5. The plan

| Piece | What | State |
|---|---|---|
| Plumbing | START and SELECT, the pause's entry and exit, the backup | Built (2) |
| Art | Aria's menu frames, panels, labels, bars, portrait, read from Aria's ROM in the image at run time | Built (4); item icons built (7) |
| Text | Aria's font and its drawing of names, descriptions and numbers into BG tiles | Built (4) |
| Main page | his status and the list, the hand, the help line | Built (4); RATE blank |
| SOULSET | the slots, the two-column list, the preview, the description and MP use | Built (4) |
| EQUIP | the same for weapon, armour, accessory | Built (4); icons (7) |
| ITEM USE | the items and their use | Built (4); icons (7) |
| ABILITY | the ability souls on and off | Built (4) |
| Controls | Aria's key repeat and sounds | Built (4) |
| Check | `soma-menu`: each page drawn, its controls, his record and the unit taking the change | Built (5.1) |

### 5.1 The check

`soma-menu` (`tools/emu_checks/soma_menu.py`, the playtest image, about 40 s): SELECT opens Fusion's map, not his
menu; START opens his main page in Aria's registers, labels and hand, with STR and ATT where Aria prints them equal to
the unit's figures; SOULSET equips the third red entry by Aria's list rule (worked out in the check from his record)
with 0xF4; EQUIP the third weapon entry; ITEM USE a Potion (HP + Aria's amount, the count one less, 0xF8); ABILITY
switches soul 0 (0xF4); closing returns to play with the kernel's copy of his record holding all four and the unit
holding the weapon and red soul; the room as it was after a second visit. Mutation `nomenu` (`SOMA_MUT_NO_AMENU`:
START opens Fusion's map) fails it from its main step on (VERIFIED, run here).

### 5.2 State at the commit (2026-11-19)

- `soma-menu` PASS; its mutation `nomenu` FAILs from its main step on (VERIFIED, run here).
- The suite: 197 unit tests OK, 246 emulator checks PASS, none failed or skipped (VERIFIED, `make test JOBS=10`). On
  the way: a first run failed 75 checks (leftover IWRAM, section 2), a second `soma-weapon-gfx-mars-demo` (code
  placement, section 2), a third `soma-moves-mars-demo` (its unpause trial closed with START, section 4).
- `make samus-mode` SHA-1 c2d1794239eca56f15543b687a53c03fb27b4994, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` 6951d5e94f42c7aa81128e1d1c43bcb110866183.
- Nobody has played it.

## 6. The lead's notes after playing it (2026-11-19)

The lead's words are in `00-lead-directives.md` ("2026-11-19: playtest notes after the menu", on the branch of the
session that took the batch's other notes). Check `soma-menu` (its new steps); VERIFIED unless marked.

| Note | State |
|---|---|
| "Items in a category aren't shown until the category is selected with A" | Built. SOULSET and EQUIP draw the slot's list while the slot column is chosen, as Aria's (section 1's screenshots: the list band shows the souls before A); A then moves the hand into it on "---". Check step `before A` (BG0 cells (3, 10) and (3, 11) map the list's fields with the slot column active); mutation `lista` (blank until A). |
| "category ordering should have a basis in the most recent soul or item used before" | Built, as Aria's four recently used of each kind (player block +0x174 HAND, +0x178 BODY, +0x17C ACCESSORY, +0x180 red, +0x184 blue, +0x188 yellow; 0xFF empty): a list is "---", then those of the four he still has, then the rest in index order (`sub_08049148`, read); equipping updates them by Aria's rule (`sub_0804AED4`, `sub_080498A0`, read: the one put away goes in front, the new one leaves when it was his last, the oldest drops when four are kept). Aria keeps none for items, so ITEM USE stays in index order. Check step `recent` (two red souls equipped in turn: the list then leads with the first, the recent bytes 0xFF 0xFF 3 1); mutation `recent`. |
| "Graphics are breaking after visiting the menu ... still there, but invisible" | Fixed. Fusion's `gSpriteGfxBackup` is 0x8000 B and `PauseScreenInit` saves all of OBJ VRAM into it (mf `globals.h`, `pause_screen.c`, read); his menu saved 0x4000, so the room's sprite graphics above 0x06014000 came back from whatever an earlier pause had left there (measured in Sector 2 room 20: OBJ VRAM 0x06014000-0x06017FFF changed by his menu as the room's first pause, not by Fusion's map; with Fusion's map first the buffer held the room's, which is why section 2's test missed it). Now 0x8000. Check step `first` (his menu as the room's first pause: all of OBJ VRAM and its palette as before, his own animating tiles aside); mutation `backup16`. |
| (found on the way) Blue souls one off | Fixed. Aria counts every soul kind at nibble byte - 1 (`SoulInventory_GetSoulTotal` called with byte - 1 by its list builder and its equip, read; the survey's castle list showed bytes 3, 4, 5 for nibbles 2, 3, 4), but the station took blue soul b's nibble to be b: `pickups.c` `give` (so a Buer picked up on the station read as Witch in the castle), the old page's tables and this menu's first version; the pickup checks' rule (`soma_pickups_major.py` `expected_bytes`) and `soma-canister-break`'s model of Aria's taking (`give_model`) shared the error, as they compared with the code's own rule. All now byte - 1. Red and yellow were right. A record already holding a station-given blue soul keeps it one nibble high (ASSUMED harmless for the lead's playtests: new games each time). |

### 6.1 State at the commit

- `soma-menu` PASS with its new steps; mutations `backup16`, `lista`, `recent` and `nomenu` each FAIL at their own
  step (VERIFIED, run here). `soma-pickups-playtest`, `soma-pickups-major`, `soma-pickups`, `soma-mode` PASS with the
  blue numbering; `soma-canister-break` PASS after its model took it (re-run after the suite).
- The suite: 197 unit tests OK; 247 of 248 emulator checks PASS; `soma-weapon-gfx-mars-demo` FAILs, the known failure
  of `m8-soma-mode.md` 58.2 (where code lands).
- `make samus-mode` SHA-1 e7a0c868ab0c18493482d7fa119f73bf94086843, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` ff262832e448a286aa83c5f1a8570488cc4d05d4.
- Nobody has played it.

### 6.2 Merged with the fixes of `m8-soma-mode.md` 60 (2026-11-19)

- The lead's word: "merge the fixes branch and rebuild the playtest image". `refs/heads/claude/jolly-moser-e4c7cf`
  (e9fc955) merged without conflict; the merge was concluded in the main checkout by commit 31cbfb9 (two parents,
  99541a5 and e9fc955), whose message is another session's directives entry.
- The suite on it: 197 unit tests OK; 248 of 249 emulator checks PASS; `soma-weapon-gfx-mars-demo` FAILs, the known
  failure of `m8-soma-mode.md` 58.2.
- `make samus-mode` SHA-1 dcc31940067e9455402d8cdb2ef54491cf05958c, byte for byte the image `soma-menu` and
  `soma-fixes-1119e` pass on in that run (VERIFIED); `make demo` 3f6e6fb7898bf7e75ba196d2762ca7596f88f89e.
- Nobody has played it.

## 7. Round 4, lane M: item icons, the opening, the status word (2026-11-19)

The lead's round 4 list: "Add item icons in menu"; "There's a small flash when entering the menu. Not a big deal but
worth mentioning if it's an easy fix"; RATE and the status word if cheap (section 4's "not as Aria"). `src/soma/amenu.c`,
symbols `soma_am_icons0`-`2` and `soma_am_icon_pal`; check `soma-menu` (its new steps). VERIFIED unless marked.

### 7.1 Item icons

**Aria's icon system, decoded** (read in `ref/cvaos` and the ROM; addresses vanilla Aria):

- `sub_08048804(x, y, kind, id)` (the description box's icon) and `sub_080488FC(x, y, kind, id, slot)` (EQUIP's
  slots) take the record from `sub_08044E94(kind, id)`: kind 2 an item (0x08505B3C + 16 id), 3 a weapon (0x08505D3C +
  28 id), 4 armour or an accessory (0x085063B0 + 20 id). The record's **+2 is the icon** (1 on; 0 none) and **+3 the
  OBJ palette row**, which is 6 in all 32 items, the weapons and the 45 armour and accessory records (read).
- `sub_0801232C(icon)` keeps an 8-cell cache (EWRAM `unk_115C8`, the icon in each, and a 0x400-byte tile buffer queued
  to OBJ VRAM 0x06013800: in the menu, OBJ tiles 0x1C0 + 2 k over 0x1E0 + 2 k, as measured). Icon n lives in sheet
  (n - 1) / 64 of the table `sUnk_084F1060`: 0x081C5E00, 0x081C7E04, 0x081C9E08, each raw 4bpp tiles behind a 4-byte
  header, eight 16 x 16 icons a row of 0x400 bytes, the icon's top two tiles at (i & 7) * 0x40 and its bottom two
  0x200 further (i = (n - 1) & 63).
- The palette: Aria's play loads OBJ rows 4-9 and 14 from the record 0x082099FC (`sub_0800C5D8`, the row table
  `sUnk_084F0DD8`), so **OBJ row 6 is that record's row 2**; the survey's dumps hold exactly those 32 bytes in OBJ row 6
  on EQUIP and ITEM USE (compared here).
- Places: `sub_0804A0B4` puts the slots' icons at (112, 50 + 16 k), drawn 8 left and 16 up: OAM (104, 34), (104, 50),
  (104, 66), as the survey measured the first two; the description's at OAM (20, 132). EQUIP's description shows the
  slot's item while the slot column is chosen and the entry's while the list is open, none for "---" (the survey's
  dumps `16-equip`, `17-equip-down`, `18-equip-list`); ITEM USE's the item under the hand.

**Built**: the menu loads OBJ row 6 from that record's row 2 as it opens and, as EQUIP and ITEM USE are drawn, copies
each icon from the image's copy of Aria's sheets into its own cache cell (HAND, BODY, ACCESSORY, the description:
tiles 0x1C0, 0x1C2, 0x1C4, 0x1C6 over 0x1E0-0x1E7, only when the icon changes) and puts 16 x 16 OBJ in row 6 at Aria's
places. Aria shares a cell when two places show the same icon; here each place has its own (the picture is the same).
OBJ VRAM and the OBJ palette are the room's again after the menu (the existing `first` and `room` steps, with the icons
on). Seen: `build/test/soma-menu/E-equip.png` shows the Knife, Casual Clothes and the Cape beside the three slots and
the Knife in the description box, as Aria's screenshot `16-equip`.

Check steps `icons equip` (Knife, Casual Clothes and the Cape worn; each OBJ's four tiles the pixels of that item's icon
in the image's sheets, found by its record; OBJ row 6 Aria's; no other icon) and `icons item` (the Potion);
mutation `noicons` (`SOMA_MUT_NO_ICONS`) fails both.

### 7.2 The flash as it opens

Measured (tracer `frames`, the playtest image, Main Deck room 8): Fusion fades the room out to black, then the
four frames in which his menu unpacked its graphics were **entirely white** (38400 of 38400 pixels; DISPCNT 0x0080):
the menu drew in forced blank, which the GBA shows white. Then six black frames and the fade in. The fix: black by
brightness from the first frame, as Aria's frame 0 (BLDCNT 0x00FF, BLDY 16, DISPCNT 0 while it draws). The black
frames are now counted in V-blanks from the moment it opens, the unpacking's lag frames included, so that, as Aria's,
the menu is black for six frames (frame 0 and 5 more) and fades in on the seventh (it was ten frames before, white and
black); the black frames between pages count the same way (3 V-blanks from the load: measured, main page to EQUIP,
the fade out over 7 frames, then 4 black frames (the fade's last and three), then 6 of fade in; Aria's are the fade's
last and 2-3 loading frames, section 3). The V-blank counter
lives in the menu's working RAM and counts only while the menu's flag holds (the callback may run once more after the
menu has handed `gNonGameplayRam` back). Closing was measured too: fade out, five black frames, Fusion's fade in; no
white frame.

Check step `flash` (from the frame his menu begins, six frames with no white pixel and black, then lit); mutation
`flash` (`SOMA_MUT_OPEN_FLASH`, forced blank as before) fails it (white 37920, 38400, 38400, 38400 in the first four).

### 7.3 The status word

Aria's `sub_080471E4`: the player block's +0x14 (his ailments): bit 0 word 2, else bit 1 word 3, else bit 2 word 1,
else GOOD, four BG0 art cells from 0x30A + 16 * word (read). Built as Aria's on the main page, SOULSET and ITEM USE
(four cells where three were drawn). The station gives him no ailment (nothing in the unit sets a bit of +0x14:
searched; the old page's cure items clear them),
so it shows one he brings from the castle, and a cure item on ITEM USE clears it. Check step `status` (bit 0 set: cells
(12..15, 9) are 0x32A-0x32D); mutation `good` (`SOMA_MUT_STATUS_GOOD`) fails it.

### 7.4 RATE: not built

Aria's `sub_08011E24` counts the bits of the castle map's explored rooms (its save data, `gEwramData` + 0x60 + 0xB4:
2 x 40 words) and prints count * 1000 / 848 in tenths of a percent at cells (23, 9) and (25, 9) (read). His record
(0x1B0 bytes: a 16-byte header and Aria's player block) does not hold the map; it is in Aria's rows of the save chip,
which a unit cannot read (the kernel exports no chip read for the units, and reads of the chip must run from RAM). Not
cheap, so RATE stays blank. Which map's rate the station should show (the castle's, the station's, or both) would be
the lead's to choose.

### 7.5 The old page: asked

The lead: "Samus equip menu still has the old black and white soma menu". Read in `menu.c`: the old text page replaces
MARS's status page (R on Fusion's map, the page of Samus's equipment) only while Soma is the hero
(`soma_status_entry` tests the switch byte); with Samus as the hero R shows MARS's own page. **Reading**: with Soma,
SELECT opens the map and R then shows the old page where the lead expects Samus's equipment page. Asked of the lead
through the coordinating session (remove it so R shows MARS's page for both heroes; R opens his new menu; R does
nothing for him). Answered: section 8.

### 7.6 State at the commit

- `soma-menu` PASS with its new steps; mutations `noicons`, `flash` and `good` each FAIL at their own steps only
  (VERIFIED, run here).
- The suite: 201 unit tests OK; 249 of 250 emulator checks PASS; `soma-weapon-gfx-mars-demo` FAILs, the known failure
  of `m8-soma-mode.md` 58.2.
- `make samus-mode` SHA-1 177d10cc9fbc382002a7fcac9e36e389ded4a977, byte for byte the image `soma-menu` passes on in
  that run (VERIFIED); `make demo` e370e652e142540698d47ec20794ecb352a3a31d.
- Nobody has played it.

## 8. The old page removed (the lead, 2026-11-19)

The lead's answer to 7.5 (`00-lead-directives.md`, "the old black-and-white page on R removed"): "Remove old page
(Recommended)": R on the station's map shows MARS's own Samus equipment page for both heroes; Soma's things live only
in his START menu. VERIFIED unless marked.

- **Retired, not deleted**: the patch `soma-status-page` now carries `"define": "SOMA_MUT_OLD_PAGE"`, so every image
  but that mutation's leaves MARS's status update (MARS address 0x0808DF30) as MARS has it, and `menu.c` compiles to
  nothing without the define (its RAM, 0x03006138-0x0300613F and 0x030061C0-0x030061C1, is then unused:
  `m3-heroes.md` 6). It is kept so that the check can show it fails with the old page back. The page's own mutations
  (`nopage`, `noequip`, `noitem`: `SOMA_MUT_NO_PAGE`, `SOMA_MUT_NO_EQUIP_ROWS`, `SOMA_MUT_NO_ITEM_USE`) went with it.
- **Check `soma-menu` step `mars page`**: while Soma plays, SELECT, then R: Fusion's pause state (PAUSE_SCREEN_DATA
  +0x28, 0x030014AC) is 1, the status page, with BG0 off in the pause screen's DISPCNT (0x7E00) and BG0CNT 0x1801;
  the old page turned BG0 on (DISPCNT 0x1F00, BG0CNT 0x0C04, measured with the mutation); B: the map again (state 0).
  Its screenshot `R-mars-page.png` shows MARS's status screen (ENERGY, MISS, PB, METROID, BEAM, BOMB, SUIT, MISSILE,
  MISC., Samus); with the mutation it shows the old page's text. Mutation `oldpage` fails this step only.
- **Check `soma-mode`**: its step page (the old page's text, his red soul stepped on it) is retired; its step again
  switches Skeleton Blaze off on his menu's ABILITY page (START, DOWN x3, A; RIGHT, A; B, B) instead of the old
  page, and still requires his slide gone afterwards (abilities 1, no slide; his record's +0x13A bit 1 cleared). The
  old page's equipment and item rows went with it: `soma-menu` covers equipping, item use and his record on the chip.

### 8.1 State at the commit

- `soma-menu` and `soma-mode` PASS; mutation `oldpage` FAILs `soma-menu` at `mars page` only (VERIFIED, run here).
- The suite: 201 unit tests OK; 248 of 250 emulator checks PASS; `soma-weapon-gfx-mars-demo` FAILs (the known
  failure, `m8-soma-mode.md` 58.2) and `fusion-elevator-mars` stopped at the runner's wall-clock limit while the
  laptop's load average was near 30 (other lanes' suites); run again alone it PASSes in 22 s (VERIFIED).
- `make samus-mode` SHA-1 3e46d01d779930c8628dd77dc95a3fbd1af32125, byte for byte the image `soma-menu` passes on
  (VERIFIED); `make demo` e370e652e142540698d47ec20794ecb352a3a31d, unchanged (the vanilla base never had the page).
- Nobody has played it.
