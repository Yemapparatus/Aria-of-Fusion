# M15: swap anywhere, from the pause menu (R2 playtest, lane SW, 2026-11-22)

The lead's decisions (`00-lead-directives.md`, 2026-11-22, the last two entries, and the coordinating session's relay of
the same day):

- "swap anywhere" replaces "swap at save rooms", asked for from the pause menu ("Pause menu entry");
- no swap from the mimic's defeat to the Omega's (2026-11-22), during boss fights and during scenes (the Readings,
  confirmed by the lead the same day);
- "save rooms only" stays as a setting, with "anywhere" the default.

The rule is seed data (CLAUDE.md): one byte of the seed region's header, read only through `kernel_swap_rule()`.

Claims are tagged **VERIFIED** (measured or read here, the method named), **INFERRED** or **ASSUMED**. Addresses are
vanilla. Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`; nothing on hardware.

## 1. Results in one page

- **The rule.** A third value, `KERNEL_SWAP_ANYWHERE` (2), beside 0 never and 1 save rooms (`kernel.h`). The
  randomizer's settings default to `"swap": "anywhere"` and SeedSpec writes 2 (`tools/rando/gen/settings.py`
  `SWAP_RULE`); `build_combined.py --swap-rule anywhere`; the header writer takes it. Images built without a seed keep
  their default, "save rooms", so `make demo` and `make demo-mars` keep their rule. Both save-room prompts (the
  castle's statue, Fusion's stations and ship) offer the swap under "anywhere" as under "save rooms" (a marked line
  each in `src/aria/swap.c` and `src/fusion/swap.c`). VERIFIED (unit tests; `swap-menu-window` reads rule 2 from seed
  1's image).
- **The menus.** Each hero's pause menu in each world has a Swap entry (section 3, 4):
  - **either hero in the castle:** Aria's START menu gets an eighth entry, SWAP, under ENEMY;
  - **Soma on the station:** his Aria-style menu gets a fifth entry, SWAP, under ABILITY;
  - **Samus on the station:** Fusion's pause has no free key, so L's dialogue (MARS's "Warp to start?", Fusion's
    sleep on the vanilla base) becomes a prompt with three answers, as the stations': "Warp, or swap characters?" over
    Warp, Swap and No ("Sleep, or swap characters?" over Sleep, Swap and No). Warp and Sleep are exactly their own.
  Choosing Swap closes the menu and swaps in place through the existing re-entry (`KERNEL_LOCAL_RESUME`, or `_LEFT` in
  the castle), the facing kept, nothing committed, nobody healed. VERIFIED (`swap-menu-castle`, `swap-menu-station`).
- **The refusals** (section 5): from the mimic's defeat to the Omega's; a boss fight (Aria's boss-fight bit, or Chaos's
  room; on the station, the room's hatches locked and not yet unlocking); a scene (Aria's scene hold; Fusion's own pause
  refuses scenes and room transitions, and Aria's menu does not open during a room transition); and, under "save rooms",
  a room with no statue (castle) or no save pad or gunship (station). Shown: the castle's and Soma's SWAP dark (A gives
  the refusal sound and nothing else); Samus's dialogue is Fusion's own (the entry absent). VERIFIED for each by a
  check step (section 7).
- **The generator** (section 6): with "anywhere" the sweep lets the other hero take over at any node reached except the
  window's nodes and a Fusion boss's arena before its event. VERIFIED by unit tests and their mutations.
- **Not built / limits:** section 8.

## 2. How a swap from a menu works

The swap is lane S's (`m14-swap.md` 3): the outgoing hero's record and the engine's live copy written as at an exit,
the other hero made active, the engine entered again with its resume entry, which loads the live copy at the spot.
What the menus add:

- **Castle** (`src/aria/crossing.c` `aria_menu_swap_leave`, kept apart from the statue's path, which lane PA is
  fixing): the spot is the one every room entry records (`sub_0801083C`: the camera's y less 0x30 in every room), not
  the statue's (`sub_08012688`, which takes the 0x30 off only in rooms one screen tall: lane S2's landing probe found
  it outside the bounds of 00-00). Measured: with the menu still showing, the camera reads 0 (the menu shows its art at
  0, 0) and the incoming hero stood at the outgoing one's screen x (142 for 414). So the swap's close first runs the
  menu's own first close step, `sub_08047B44` (BG1 set back to the room with its saved position), then records the
  spot. Then 414 for 414, both directions. VERIFIED (`tools/spikes/swap-anywhere/castle_try.py`; `swap-menu-castle` A,
  B; its mutation `aria-no-restore`). No `VISITOR_STATUE`, no `swap_heal`: a swap away from a save room is no rest.
- **Station** (`src/soma/swapmenu.c`, `src/fusion/menu_swap.c`): the menu closes as it does (his menu's fade; Fusion's
  pause's own close, its state 2), with the swap's exit made pending (`fusion_xing_exit` = 0x10000 | the resume entry).
  The first in-game step after the pause is InGameHandler's case 0 (mf agbmain.c: a pause's end sets sub-mode 0), whose
  hook hands over (`hooks.s` `fusion_hook_ingame_case0`, `fusion_leave`). The screen stays black from the menu's fade
  to the re-entry. VERIFIED (`swap-menu-station` A, B, judged as crossings).
- **Fusion's resume pose** (`crossing.c` `fusion_resume_swap`, marked): `SramLoad_CurrentSave` (0x0807FE60, read in mf's
  disassembly) puts every loaded file in the loading-save pose (0x3D), which a save pad takes; away from a pad that is
  the save's animation, facing the screen (measured: pose 61 after the first version's swap). The pose saved in the live
  copy (save +0x61) now decides: a pad's, the ship's or the loading pose keep 0x3D (the stations' swap as before);
  otherwise standing (crouching, a ball, or a ladder's or a ledge's pose as saved), the direction as saved. VERIFIED
  (`swap-menu-station` B: pose 0, the direction kept; mutation `loading-pose`). Every save-room check passes unchanged
  (section 7).
- **Main Deck room 0** (the docking bay with the ship, a defect found by reading and fixed at the coordinating
  session's word, 2026-11-22): RoomReset's loaded-file branch (mf room.c) puts the hero of any loaded file in that room
  at the ship's spot (block 25, x 1600). Measured (`tools/spikes/swap-anywhere/room0_probe.py`, the playtest starts):
  Samus at x 676, L, Swap: Soma at x 1600, then taken by the ship (pose 32). Fixed: a swap's resume away from a pad sets
  `fusion_xing_resume` to 2 (`crossing.c`), and the existing RoomReset hook (`hooks.s` `fusion_hook_roomreset_loading`,
  0x08064D50, no new site) takes the byte and goes on to the loaded file's return past the room 0 case (0x08064D78),
  so the saved position stands; in every other room that case does nothing. Then Soma at 676, y 703, standing, facing
  left, the ship idle. VERIFIED (the probe; `swap-menu-station` E: 1428 for 1428; its mutation `room0-ship`: 1600).

## 3. The castle: Aria's START menu (`src/aria/menu_swap.c`, `menu_swap.s`)

Read in cvaos asm `code_08040A38.s` (the page machine `sub_08047764`, its jump table at 0x0804779C) and measured
(`tools/spikes/swap-anywhere/menu_probe.py`): the main page's seven labels are BG0 rows 12-18, columns 2-7 (art tiles
0x340 + 16 i, palette 3 under the hand, 7 otherwise), the cursor is gEwramData+0x25553, the frame is BG1 with its bottom
border at row 19. VERIFIED.

- **Three words** (granted): entries 2 (the main page's fade in: the eighth row drawn), 3 (the keys) and 7 (the close)
  of the page machine's table; each falls through to the vanilla case otherwise.
- **The eighth row.** SWAP at row 19; the frame's bottom border becomes an interior row (BG1 row 19 takes row 18's
  cells), so the frame runs to the screen's edge. The label is composed at run time from the menu's own letters (S of
  SLEEP, the M of ENEMY upside down for the W, A of ABILITY, P of EQUIP; the art's letters are colour-1 pixels in their
  rows 0-5) into BG0 tiles 0x1F0-0x1F5: no ROM byte in the repository. Grey (row 7), white under the hand (row 3), dark
  when refused (row 10, whose colour 1 is a dark grey). Its own help line: "Swap characters.", "Swap only in a save
  room." or "Cannot swap characters now." Picture: `build/swap-anywhere/castle/2-on-swap.png`, looked at.
- **Keys.** UP from SOULSET and DOWN from ENEMY reach SWAP; from it UP goes to ENEMY and DOWN to SOULSET (the list
  wraps as vanilla's). A: the close (state 7) with the cursor left on 7, which case 7 reads as the swap's close; refused,
  sound 0xEF only. B on SWAP puts the cursor on SOULSET first, so the close is vanilla's.
- Absent under the rule "never" and outside the kernel's adventure. Samus's pause page (the status page dressed as hers,
  `life.c`) is the same menu, so both heroes have it. VERIFIED (`swap-menu-castle` A as Soma, B as Samus).

## 4. The station: Soma's menu and Samus's pause

**Soma** (`src/soma/swapmenu.c`, a few marked lines in `amenu.c`): SWAP is the fifth entry at row 16 of his Aria-style
menu, drawn and coloured as the castle's, with the same help lines. His menu's input used to run only with his record
valid; SWAP now works without it too (a Soma swapped in before he has been in the castle has no record, `m14-swap.md`
9.2), the other entries still refusing. Pictures: `build/swap-anywhere/station-soma/1-on-swap.png`. VERIFIED
(`swap-menu-station` B).

**Samus** (`src/fusion/menu_swap.c`, `menu_swap.s`): Fusion's pause has every key taken (MARS: L warp, R status, SELECT
change map, A room name; VERIFIED on screen, `tools/spikes/swap-anywhere/station_look.py`), so the entry is in L's
dialogue. Read in mf's `pause_screen.c` and the disassembly of EasySleepMenuSubroutine (0x0807ED20), measured:

- the dialogue is BG0 (char base 0, map 0x0600C000, palette row 15): its question a text line of tiles 0x300-0x31B over
  0x320-0x33B (map rows 4-5), its answers 4-tile pieces at the rows' ends (map rows 8-9), its text Fusion's font in
  colours 2 and 3; its cursor the pause screen's OAM entry whose x is gNonGameplayRam+0x3A (60 Yes, 140 No), its state
  gNonGameplayRam+7 (0 No, 1 Yes, 2 on the Yes path); MARS's warp is that Yes path (`start-warp.s` replaces its step 4);
  the pause screen's own state is gNonGameplayRam+0x28 (5 this dialogue, 2 close). VERIFIED.
- **Two longjumps** (granted, every base, the same bytes): EasySleepMenuInit's entry (0x08077500): at its stage 7,
  before BG0 shows, our question and answers are drawn with Fusion's `TextDrawCharacter` over the dialogue's own tiles
  (the first answer gets the 7 tiles after our 200-px question: "Sleep" is wider than a 4-tile piece, measured);
  EasySleepMenuSubroutine's entry (0x0807ED20): our keys while ours is drawn (map cell (24, 8) empty and (7, 8) our first
  answer mark it). LEFT and RIGHT move (sound 0x1FA, no wrap; places 44, 92, 140), the cursor starts on No; A on Warp
  (Sleep) is the dialogue's own Yes path (its state 2), on Swap the pause closes with the swap pending, on No (or B, L, R)
  the dialogue closes. Pictures: `build/swap-anywhere/station-samus-mars/2-on-swap.png` ("Warp, or swap characters?",
  "Warp  Swap  No") and `station-samus/2-on-swap.png` (the vanilla base's "Sleep"), looked at.
- Refused, the dialogue is Fusion's (MARS's) own: the entry absent. Only while Samus is the hero (Soma's pause is his
  menu).

## 5. The refusals (each the lead's or a Reading the lead confirmed, 2026-11-22)

| Refusal | Castle (`menu_swap.c` `swap_refusal`) | Station (`swapmenu.c`, `src/fusion/menu_swap.c`) |
|---|---|---|
| The mimic's defeat to the Omega's | world flags bit 3 set, bit 2 (the flight after the Omega) not | the same, and in images with the station's goal `fusion_goal_swap_locked` (MARS's SaxDefeated, the event counter below 0x6C), which also writes bit 3 |
| A boss fight | gEwramData+0x42C bit 1 (set by every boss but Chaos for its fight: `freeze.c`'s reading); Chaos's room 11-20 (**Reading**: the bit is not set for him) | the room's hatches locked and not yet unlocking: gLockedHatches (0x03004E3B) != 0 with gDoorUnlockTimer (0x03000046) >= 0 (mf room_effect.c, room.c: a boss's or an ambush's lock; **Reading**: an ambush counts as a fight) |
| A scene | +0x42C bit 0 (a scene holds the hero); Aria's own START is refused in scenes (INFERRED) | Fusion's pause is refused in scenes (`ProcessPauseButtonPress`: gDisablePauseFlag, gPreventMovementTimer, the pads' poses; read) |
| A room transition | the menu does not open (it runs only in play) | the pause does not open (sub-mode 2 only) |
| An elevator ride (batch 16, lane K; `m14-swap.md` 11.2) | no elevators | gSamusData.pose SPOSE_USING_ELEVATOR (0x17), from the press on the platform to the stop, for either hero; Fusion's own pause allows the ride, so the menus refuse it |
| Rule "save rooms" | no save statue in the room (an entity whose update is Object1CUpdate) | no save pad (0x1F) or gunship (0x1A) among the room's primary sprites |
| Rule "never" | the entry absent | the entry absent |

Measured: in the demo's start rooms (00-00, 1/41) and under the ship in the playtest starts (Main Deck room 0) the hatch
lock is clear (`tools/spikes/swap-anywhere/hatch_probe.py`: gLockedHatches 0 for 600 frames from New). VERIFIED.

## 6. The generator (`tools/rando/logic/world.py` `_swap_windows`, `swap_ok`; `reach.py`)

- With the rule "anywhere" the sweep's other hero takes over at any node a hero has reached, except
  - the window: the mimic's node, the Flight Controls and the escape (`no_swap`);
  - a Fusion boss's arena while its event is not set (`boss_room`: 67 nodes of 12 arenas; the bosses are the events a
    hero's table overrides, `capabilities.json` "events"; the SA-X's room is left out: a hub, locked only at the fight,
    which the window covers). The castle's bosses are their rooms' trigger nodes, reached only by winning, so nothing more.
  - (batch 16, lane K) the middle of an elevator ride: the nodes of an area whose every node is an Elevator edge's end
    (`ride`: the Main Elevator Shaft's two nodes); a ride's two platforms take a swap (`m14-swap.md` 11.2).
  Scenes and room transitions are moments, not places: nothing to refuse in the graph.
- Settings default "anywhere" (SWAP_RULE 2); "save_rooms" (1) and "never" (0) stay. The fill and the self-test sweep with
  the seed's own rule (unchanged mechanism, lane G's `_swap`).
- Unit tests (VERIFIED, each with its mutation failing it): `test_no_swap_from_the_mimic_to_the_omega_anywhere`
  (`window_swap`), `test_no_swap_in_a_boss_fight` (`boss_swap`: Arachnus's arena, only Soma may enter and only Samus may
  fight: not won; won when she may enter), `test_the_swap_rule` (anywhere added), `test_the_seeds_own_swap_rule` (the
  default 2; "save_rooms" 1 still generates; the old `swap_anywhere` mutation still fails it);
  `test_surplus_tanks_at_drops` now sweeps with the seed's own rule.

## 7. Checks and breakages

`tools/emu_checks/swap_menu.py` (module docstring for the steps):

| Check | What | Image |
|---|---|---|
| `swap-menu-castle` | A Soma to Samus from the menu (SWAP white under the hand, the same x, facing left, his record not healed, nothing saved); B Samus to Soma (the same, her record not healed); C the boss-fight and scene bits: SWAP dark, A does nothing | the demo with rule anywhere |
| `swap-menu-station` | A Samus's L dialogue ours, places 140, 92, 44, B closes it, Swap: Soma where she stood, facing as she did; B his menu: refused with the hatches locked, then Swap: Samus where he stood, standing, not in the loading pose; C her dialogue Fusion's own with the hatches locked; D Warp takes the dialogue's own Yes path; E Main Deck room 0 away from the ship: Soma where she stood, not at the ship | the MARS demo with rule anywhere and his New on the station |
| `swap-menu-rules` | R1 `make demo` (save rooms): SWAP dark in 00-00, white and swapping at the statue room 00-36; R2 rule never: no eighth row; R3 `make demo-mars`: her dialogue Fusion's own in 1/41 | the shipped demos, the never image |
| `swap-menu-window` | W1 castle: white, dark with world bit 3, white with bit 2 too; W2 station: ours, then MARS's own once SaxDefeated is set | goal-mimic's image (one pool, the station's goal, seed 1, so rule 2) with the demo's starts |

Breakages (`AOF_SWAP_MENU_MUTATE=NAME`), each run on the checks named, each FAIL (VERIFIED, 2026-11-22):

| Breakage | What it breaks | Fails (the first problem) |
|---|---|---|
| `aria-no-entry` (ARIA_MUT_MENU_NO_SWAP) | no eighth entry | castle A (UP from SOULSET reaches ENEMY), rules R1 |
| `aria-no-refusal` (ARIA_MUT_MENU_NO_REFUSAL) | the castle's SWAP never refused | castle C (the swap made in a fight), rules R1, window W1 |
| `aria-same-hero` (ARIA_MUT_MENU_SAME_HERO) | the re-entry keeps the hero | castle A |
| `aria-no-restore` (ARIA_MUT_MENU_NO_RESTORE) | the spot read while the menu shows its art | castle A and B (x 142 for 414, 120 for 142; the re-entry not judged a clean crossing) |
| `fusion-no-entry` (FUSION_MUT_MENU_NO_SWAP) | Samus's dialogue never ours | station A |
| `fusion-no-refusal` (FUSION_MUT_MENU_NO_REFUSAL) | hers never refused | station C, rules R3, window W2 |
| `loading-pose` (FUSION_MUT_MENU_LOADING_POSE) | the incoming hero in Fusion's loading pose | station B (Soma held in it: his START opens nothing) |
| `room0-ship` (FUSION_MUT_ROOM0_SHIP) | Main Deck room 0's loaded-file placement left as it is | station E only (Soma at x 1600 for 1428) |
| `soma-no-entry` (SOMA_MUT_SWAP_NO_ENTRY) | no fifth entry | station B |
| `soma-no-refusal` (SOMA_MUT_SWAP_NO_REFUSAL) | his SWAP never refused | station B (the swap made with the hatches locked) |
| `soma-no-exit` (SOMA_MUT_SWAP_NO_EXIT) | his menu closes without the swap | station B (no hand-over) |
| unit `window_swap`, `boss_swap` | the generator's two windows | their unit tests (section 6) |

Besides, the checks at risk from the shared changes were run on the final code before the suite and pass:
`swap-station`, `swap-station-mars`, `ship-prompt`, `ship-landing` (the resume pose), `swap-statue`, `swap-statue-mars`,
`goal-mimic` (the prompts under rule 2), `heroes`, `heroes-mars`, `doppel-castle`, `doppel-station`, `soma-menu`,
`soma-menu-r5` (the menus), `soma-weapon-gfx`, `soma-weapon-gfx-mars-demo`, `soma-cost-mars-demo` (the Soma unit's code
moved), `samus-mode`, `soma-mode`. VERIFIED.

The whole suite: section 9.

## 8. Not built, and limits

- **Mid-air and ladders on the station**: the saved pose decides (section 2); a hero swapped in mid-air stands and the
  next update makes it a fall (ASSUMED from Fusion's standing pose's ground test; not measured), a ladder's pose is kept
  as saved (not measured).
- **The castle**: a swap mid-air or in a slide re-enters through Aria's resume, which places the hero at the recorded
  screen position (as SLEEP's suspend does); not measured outside standing.
- **Chaos's second form**: only Chaos's first room (11-20) is refused besides the boss bit; whether his later form sets
  the bit was not measured.
- Samus's dialogue is absent (not greyed) when refused: Fusion's dialogue has no plain way to grey one answer.
- FILE 2, power cuts during a menu swap's writes (the same journalled routines as the statue's), and hardware: not
  covered.

## 9. Resources (granted 2026-11-22, R2-ram.md; rows in `m3-heroes.md` 6), the suite

- Aria: the words 0x080477A4, 0x080477A8, 0x080477B8; BG0 tiles 0x1F0-0x1F5, BG0 map row 19 columns 2-7 and BG1 map row
  19 columns 0-8 while the main page shows; the menu's cursor byte value 7.
- Fusion: longjumps 0x08077500 and 0x0807ED20 (every base); the L dialogue's own BG0 tiles and map rows while it shows.
- Soma unit: one byte in `struct Wk` (gNonGameplayRam, the menu's own); BG0 tiles 0x1F0-0x1F5 and map row 16 while his
  main page shows.
- No new RAM in play, no OBJ tile, palette row, chip row or kernel RAM.

**The suite** (`make test JOBS=10` at a585771, the code of this page with m1 8ee230b merged; VERIFIED): 402 unit tests
OK; 443 emulator checks (the 439 of `--list` before, and the four of section 7): 440 PASS, and three whose tracer exited
under the laptop's load (`soma-elements-b`, `soma-charge-mars-demo`, `soma-boss-serris`: "tracer exited", no problem of
their own), which PASS when run again alone.

**After the report (2026-11-22, the room 0 fix):** `swap-menu-station` with step E and its breakage run (PASS; the
breakage fails E only); the swap checks (`swap-statue`, `-never`, `-mars`, `swap-station`, `-mars`,
`swap-first-station-mars`, the four `swap-menu-*`) and `make test-unit` at 579af8e (the code of the fix): the twelve swap and ship checks (with `ship-prompt`, `ship-landing`)
PASS; 402 unit tests OK. VERIFIED. The full suite was not run again (lane I's).

## 10. The lead's 2026-11-23 report: the hero kept moving through a swap (fixed)

> If I pause when actively walking, and then use the swap feature, the character continues moving during the loading
> animation, phasing through walls and breaking the game.

The lead (through the coordinating session): it was on the station.

- **Reproduced** (`tools/spikes/swap-anywhere/moving_probe.py`, the hero's place every frame from Swap's choice; the
  demo images with the rule "anywhere", Soma's New on the station; VERIFIED):
  - **station, Soma's menu**: Soma walking left at 1/41, the pause opened mid-step, Swap: Samus came in standing with
    the live copy's xVelocity (-48), slid left 6 px a frame from the first frame of play with no key held, off the
    platform and down the shaft;
  - **station, Samus's L dialogue** (Samus walking, then Soma) and **the castle's START menu** (Soma walking, then
    Samus): the incoming hero stood still from the choice until play.
- **Why.** Fusion's live copy is its save file, which keeps gSamusData whole: the velocities, the forced movement, the
  Speed Booster's counter. Before this lane every resume put the hero in the loading-save pose, which stands still;
  section 2's pose (standing, crouching, a ball) let the saved velocity run on. Neither the menu (the game is paused)
  nor a held key moved the hero: the motion was the saved one.
- **Fixed** (`src/fusion/crossing.c` `fusion_resume_swap`, marked): a swap's incoming hero starts still: xVelocity and
  yVelocity 0, the turn, the forced movement, the wall jump's timer and the Speed Booster's counter cleared. Measured
  after: Soma's walk then Samus: 524 for 524, still; his jump then Samus: x 488 kept, she falls straight down; his
  slide (a jump at the measurement, DOWN + A) then Samus: x 481 kept, she falls straight down. VERIFIED. The Speed
  Booster was not tried (the demo's Samus does not own it): its counter is cleared with the rest (INFERRED to stop it).
- **Check** `swap-menu-moving` (`tools/emu_checks/swap_menu.py`): M1 the castle's START menu, M2 Soma's station menu, M3
  Samus's L dialogue; each walks, opens the pause with the direction held, lets go, chooses Swap, and judges the place
  from the choice (Fusion: every frame of the fade and the re-entry; the castle: in play only, its menu showing its art
  at camera 0) to 60 frames in play with no key held: unchanged. PASS. Its breakage `swap-keeps-motion`
  (FUSION_MUT_SWAP_KEEPS_MOTION, the saved motion kept) fails M2 (in play 518 to 461, 1263: the slide and the fall).
  VERIFIED.
- **Run at 322610c** (m1 fa69a7d merged): the thirteen swap and ship checks (with `swap-menu-moving`) PASS; the breakage
  fails M2 only; `make test-unit`: 448 tests OK. VERIFIED. The full suite was not run (lane I's).

## 11. The lead's 2026-11-24 notes (lane SW, stopped at the coordinating session's usage limit)

**1. "I swapped characters next to an open boss door in the castle, when I finished the swap, the door had closed, and
wouldn't open": not reproduced.** Read (cvaos asm `code_08040A38.s`): a castle boss door (special object 0x02) is
deleted at its create when its boss's beaten bit is set (gEwramData+0x37E, bit = its var B; var A <= 1), and in its
closed state (20) it opens only when that bit is set (then state 21, 22). Measured (`tools/spikes/swap-anywhere/
door_probe.py`, Creaking Skull's room 00-10, the demo with rule "anywhere"; VERIFIED):
- entered with the bit clear: the door (var A 1, var B 11) in state 20 and the fight bit set: the menu's Swap is refused;
- the fight won by poking (the boss's entity removed, bit 11 set, the fight bit cleared): the door opens (state 22); Swap
  from the menu there: after the re-entry the room has no boss door at all (the bit is in the live copy, so the create
  deletes it), as on a normal entry after the boss is beaten;
- entered with bit 11 set: no door before or after a swap.
So with this door the swap cannot leave a closed door. Not tried: the other boss door kind (special object 0x04), a
door whose var A is above 1, the bosses after Creaking Skull, and a real fight. **Open:** which boss and door the lead
saw (a room name, or the hero's place, would let it be measured).

**2. "Make the station swap faster": already so for a swap away from a pad.** Fusion plays the save-loading jingle only
for a loaded file whose hero is in the loading-save pose (mf `sound_event.c`: `unk_38a8(17, 0)` when gSamusData.pose is
SPOSE_LOADING_SAVE), and since section 2 a swap away from a pad gives the incoming hero the saved pose (standing), so
neither the jingle nor the pose's animation runs. Measured (`moving_probe.py`, Soma's menu at 1/41): from Swap's A to
the incoming hero in play, 31 frames, still. A swap at a station's pad or at the ship keeps Fusion's own loading pose
and jingle (the coordinating session: "a pad swap may keep Fusion's own"; the ship needs the pose, or it takes the
incoming hero aboard again). VERIFIED by reading and the probe's frames; the jingle itself was not listened to.

**3. L+R, and 4. the recharge rooms and statues healing both heroes: not started** (usage). Design notes for the next
lane: L+R needs a frame counter in each engine's play (a byte; the castle's HUD hook and the Soma unit's update already
run each frame, Samus on the station needs a hook or the Fusion unit's existing per-frame code) and a measurement of
each game's own L+R (Aria: the back dash on L and R; Fusion: R arms missiles, L aims), then the menu swap's own path and
refusals. Healing both: the statue's own path already heals the incoming hero's record at a swap (`swap_heal`,
`crossing.c`); a save or a recharge would heal the other hero's record the same way through `kernel_hero_write`.

## 12. The lead's 2026-11-24 answers: pad swaps without the jingle; both heroes healed (built)

The lead: "Yes, skip it, disregard the usage limit"; pad swaps skip the jingle; "Recharge rooms and Aria save rooms
should heal both Soma and Samus" (`00-lead-directives.md`, 2026-11-24).

- **Pad swaps skip the jingle** (`src/fusion/crossing.c` `resume_pose`, marked): a swap made on a station's save pad
  (the saved pose 32, outside Main Deck room 0) now gives the incoming hero the standing pose, so Fusion's
  save-loading jingle and its animation do not run (mf `sound_event.c` plays the jingle only for the loading pose);
  SavePadInit's loaded-file branch leaves the pad idle after its prompt, so the hero stands on it and walks off. The
  ship (Main Deck room 0, the same pose 32 at its prompt) keeps the loading pose: GunshipInit takes a loaded file's
  hero aboard again unless she is in it. Measured (`tools/spikes/swap-anywhere/pad_probe.py`, Soma -> Samus at 1/1's
  pad, from Swap's A to Samus in play and free): **315 frames before, 44 after**. VERIFIED. The swap and ship checks
  pass with it (`swap-station`, `swap-station-mars`, `ship-prompt`, `ship-landing`). Its define FUSION_MUT_PAD_JINGLE
  brings the old pose back; no check judges the frames (the probe is the measurement).
- **Both heroes healed** (the coordinating session's Reading: each hero's own healing):
  - **the castle's save rooms** (`crossing.c` `aria_heal_other`, called at the statue's touch from `swap.c`
    `aria_swap_prompt`, one marked line, every rule): the other hero's record is healed as `swap_heal` heals the
    incoming hero's (Soma's HP and MP, Samus's energy, missiles and power bombs), written only when it changes;
  - **the station's recharge rooms and the ship** (`src/soma/life.c`, the existing refill hooks): once the pad's own
    figure is full, Samus recharging fills Soma's record (HP at an energy step, MP at a missile step); Soma recharging
    fills Samus's figures where they live while he is the hero, Fusion's gEquipment (energy; missiles and power bombs),
    which `soma_life_store` writes into her record at his exit or save. Fusion's save stations still do not heal.
  - **Check** `swap-heal`: H1 the castle: Soma's record at 55 after a menu swap to Samus; her touch of 00-14's statue:
    his record 320 (his maximum). H2 the station: Samus at energy 30, missiles 1, swapped to Soma; Sector 1's recharge
    room (1/11) loaded through its door, his walk onto the pad: her energy 99 of 99, missiles 10 of 10. PASS. Breakages:
    `no-heal-other` (ARIA_MUT_NO_HEAL_OTHER) fails H1 (55); `soma-no-heal-other` (SOMA_MUT_NO_HEAL_OTHER) fails H2 (30).
    VERIFIED. Not covered by the check: Samus recharging with Soma's record valid on the station (a Soma who has been
    in the castle; the same kernel path as H1's).

## 13. L and R held ask for a swap (the lead, 2026-11-24: "Add a feature to swap characters by holding the two triggers")

- **What the player does:** in play, L and R held together with nothing else (no direction, no A, B, SELECT or START)
  for 60 frames (one second) in a row ask for a swap, in both worlds, as either hero. The menu's rules decide: absent
  under the rule "never"; refused (the castle: Aria's refusal sound once; the station: nothing, as Fusion's own refused
  pause) until L or R is let go; allowed: the castle darkens over 16 frames with the hero held (as the statue's swap)
  and swaps through the menu's path (`aria_menu_swap_leave`); the station begins the room's black fade with the swap's
  exit pending (as `fusion_station_swap`), Fusion's own pause rules first (`ProcessPauseButtonPress`: not on a pad,
  saving, dying, with a power bomb or with the pause disabled).
- **Where:** the castle: `src/aria/menu_swap.c` `aria_lr_frame`, called once a frame from the HP display's draw
  (`doppel.s` `aria_dg_hud_hook`, one marked call; the frame counter in `aria_swap_state` +7 guards the draw's repeated
  calls), its count in `aria_swap_state` +2 while neither the statue's dialogue nor the landing is up. The station:
  `src/soma/swapmenu.c` `soma_lr_frame`, called from his HUD draw (`hud.c` `sa_hud_draw`, Fusion's HudDraw replaced,
  every in-game frame for either hero), its count in Fusion EWRAM 0x020334FB (granted 2026-11-24). No new patch site.
- **Each game's own L and R** (measured by the check's "no swap" steps, VERIFIED): Aria: L is Soma's back dash (a
  press: a tap does not hold), R his guardian soul; R held with L tapped four times, L+R with a direction, and L+R held
  30 frames swap nothing. Fusion: R arms missiles, L aims diagonally; L+R with B (her diagonal missile shots) and L+R
  with a direction swap nothing. What still happens during the second of holding: each game's own response to the
  presses (a back dash, a guardian soul, her aim and armed missiles); a player who holds L+R alone and still for a
  second, aiming her missiles without shooting, does swap (**Reading**).
- **Check** `swap-lr`: L1 the castle (no swap from the back dash under R, L+R+LEFT 90, L+R 30, L+R 90 in a boss fight;
  L+R held: Soma to Samus, judged as a crossing, 79 frames from the press to the hand-over; again: back to Soma); L2 the
  station (no swap from L+R+B 90, L+R+LEFT 90, L+R 30, L+R 90 with the hatches locked; L+R held: Samus to Soma, 74
  frames; again: back to Samus). PASS. Breakages `lr-short-aria` (ARIA_MUT_LR_SHORT) and `lr-short-soma`
  (SOMA_MUT_LR_SHORT): 4 frames enough: each fails its world's step (the 30-frame hold swaps). VERIFIED.

**Runs at 5c36f28** (m1 5e8f972 merged; VERIFIED): the swap and ship checks (`swap-statue`, `-never`, `-mars`,
`swap-station`, `-mars`, `swap-first-station-mars`, `ship-prompt`, `ship-landing`, the five `swap-menu-*`, `swap-heal`,
`swap-lr`) PASS, with `statue-twice-samus`, `statue-twice-soma`, `soma-cost`, `soma-cost-mars-demo`, `soma-weapon-gfx`,
`soma-weapon-gfx-mars-demo`, `heroes`, `heroes-mars`, `doppel-castle`, `soma-life`, `-mars`, `-mars-demo`, `soma-pads`,
`soma-carried`, `-mars-demo`, `soma-fixes-1118`, `samus-mode`, `soma-mode`, `adventure`, `adventure-mars`. `swap-statue`'s
step E was changed: Soma's record is now filled at the statue (section 12), where it expected his 55. `make test-unit`:
OK. The full suite was not run (lane I's).

## 14. Batch 14: the lead's playtest notes of 2026-11-26 (broken blocks, warps to start)

The lead's words (`00-lead-directives.md`, 2026-11-26, the two playtest entries and "what a warp to start keeps", on
m1): "Swapping characters refreshes the room state, which respawns enemies and breakable blocks. The enemies isn't a
huge issue"; "If the player stands where a breakable block was and then swaps characters, that character will swap and
clip inside the new blocks"; "I had the same momentum bug occur when I warped to start"; "Add an option to warp to the
start of the castle from inside the castle"; "Add an option for Soma in the Station to warp to start without swapping
to Samus first"; "Warp to start loses anything not done since the last save". Readings confirmed ("All correct"): a
block that cannot be kept broken must at least never leave the hero inside solid ground after a swap; the castle's warp
is a pause-menu entry beside SWAP, for either hero, to the castle's first room; Soma's station warp goes where Samus's
goes. Readings recorded with the last answer: the hero who warps stays the hero; no refusals but the menus' own.

### 14.1 A swap keeps the room's broken blocks

- **The station** (`src/fusion/blocks.c`, called from `fusion_store_live`, `fusion_quicksave` and the room load's door
  tail in `hooks.s`; no new site, no RAM): Fusion remembers a broken block across a room load only in its never-reform
  list (`gNeverReformBlocks`, EWRAM 0x02036000, per area 512 bytes of {room, x, y}, Main Deck's twice that; counts at
  IWRAM 0x03000033 + area; the room load clears each listed tile to air, `BlockRemoveNeverReformBlocks`). A swap's
  re-entry is a room load, so every other broken block came back. As a swap leaves (the exit's target the resume
  entry), the room's clipdata is decompressed from ROM into a scratch buffer (`RleDecompress`, into gDecompBg0Map's
  12 KiB) and every tile that is air now and breakable in ROM (MARS's ClipdataTile 0x50-0x61 but 0x5F, 0x6B-0x6D,
  0x70-0x77: shot, missile, bomb, power bomb, speed, screw, crumble, both bomb chains; the hidden tanks excluded) gets a
  temporary entry, behind a marker entry {0xFE, n, 0xA5}, the area's count raised so that `SramWrite_WorldData` saves
  them (it saves count x 3 bytes). The next ordinary room load, any other exit and a station save take them out again
  (`fusion_swap_blocks_cleanup`), so a reforming block reforms on the next visit as Fusion's own would. VERIFIED
  (`swap-blocks` B1, B4).
- **The castle** (`src/aria/menu_swap.c`): Aria keeps its breakable walls (special objects 0x08 and 0x09) broken by
  save flags (gEwramData+0x344, bit var B: Object08Create and Object09Create delete a wall whose bit is set), and the
  swap's live copy carries them: 16 of the castle's 18 walls stay broken through a swap. The two in 05-14 (special 0x08,
  var B 0, var A 15 and 16) have no flag and are rebuilt by every load of their room (census read from the ROM:
  `tools/spikes/swap-anywhere/walls_census.py`); while one of them is broken (the room's entity list in ROM names it
  and no live wall has its var A) SWAP is refused in that room (dark, A does nothing), so no swap rebuilds a wall around
  the hero: the confirmed Reading. VERIFIED (`swap-blocks` B2, B3).
- Enemies still come back with a swap (the lead: acceptable).

### 14.2 Warps to start

- **What the player sees.** The castle's START menu: row 19 holds SWAP; RIGHT shows WARP in its place, LEFT goes back
  (the frame has no ninth row, and the two words side by side do not fit inside it); WARP alone under the rule "never".
  Soma's menu on the station: the same on its fifth row (MARS bases only, where Samus has a warp). The help line says
  so, on two lines ("Swap characters." / "RIGHT: warp to the start."; "Warp to the castle's start." / "LEFT: swap
  characters."). A on WARP asks ("Lose what is not saved and" / "warp?  A: yes  B: no"); a second A warps, B or a move
  takes the question back. Samus keeps L's dialogue (Warp, Swap, No). WARP is composed from the menu's own letters as
  SWAP is; its R is EQUIP's P with a leg drawn by code. Pictures: `build/test/warp-start/V1-warp.png`, `V1-ask.png`,
  `V4-ask.png`, looked at.
- **What a warp does** (the lead's answer): the active file's checkpoint is restored exactly as a death restores it
  (every live copy := its committed copy and the shared block; never saved: New in the same file), the hero who warped
  stays the hero, and is set down at the start of the world the warp was made in: the castle's first room 00-00
  (arrival `aria:castle-corridor-00-00`, through its door; `layout.json` front_end.warp_arrival_castle) or the
  station's MARS StartingLocation (as MARS's own warp sets it: area, room, door, position, the room's track; Main Deck
  room 0 with MARS's fixed position). Nothing is committed. Refused nowhere but where the menus are (scenes, room
  transitions).
- **How.** `kernel_warp_entry(arrival)` (`src/kernel/handover.s`, ARM, never returns; the arrival rides in the
  request's high half, since QUIESCE zeroes r5-r8): `kfront_main(KFRONT_WARP)` (`front.c`) reads the hero, runs
  `ksave_continue` (the death's restore), sets that hero active again (`kernel_hero_set_active`) and launches the
  arrival. The castle (`src/aria/crossing.c` `aria_menu_warp_leave`, from the menu's close as the swap's) writes
  nothing first. The station: Soma's WARP and Samus's dialogue make the warp's exit pending (0x10000 | 0x7FFB); the
  first in-game step after the pause hands over (`fusion_leave`, which writes nothing for a warp); Fusion's new local
  entry `KERNEL_LOCAL_WARP` (0x7FFB, accepted by the token and by `kernel_handover`) runs `fusion_warp_start`: the
  restored live copy loaded as `fusion_load_live` loads it, with MARS's StartingLocation written into it first exactly
  as `@ReloadAtStart` writes it (MARS's data through its reserved pointer, MARS address 0x087FF014); with no copy of
  Fusion in the checkpoint (never saved, or saved in the castle before Fusion was ever left), Fusion's new game, which
  MARS starts at the same place (`SetSamusExitPos`, after her record is taken: `FUSION_PLACE_WARP`). After a loaded
  copy the hero plays Fusion's "loading a save" animation (213 frames from the first lit frame, measured), as after
  MARS's own warp. VERIFIED (`warp-start`).
- **Samus's L warp changed to match** (`src/fusion/menu_swap.c` `fusion_sleep_menu`): on a MARS base the moment the
  dialogue, ours or MARS's own, is on its Yes path, the pause closes with the warp pending; MARS's `@ReloadAtStart` (a
  reload of the EWRAM copy of her last arrival, swap or save: `m1-mars-base.md` 18) no longer runs. The vanilla base's
  Sleep is unchanged.
- **The momentum** (20ac12f): MARS's warp reloaded the EWRAM copy `fusion_store_live` builds, which kept the motion of
  the hero who left (measured: Soma's walk stored at -48 a frame, Samus swapped in still, L's Warp: she slid left out
  of the room from the first frame of play, `tools/spikes/swap-anywhere/warp_probe.py`). The copy is now built with the
  velocities, turn, forced movement, wall-jump timer and Speed Booster counter at zero (the live state put back for the
  ship's departure). Under the restore a castle statue save makes that copy the committed one, so the fix still
  matters. VERIFIED (`swap-menu-moving` M4).
- **Measured in the checks** (frames at 59.73 fps): black from the menu's last dark frame to the lit room, castle 28-29,
  station 19-20; judged as a death's restore is (no lit frame inside; a crossing's budget does not apply).
- **Not measured:** a never-saved warp where MARS's StartingLocation is Main Deck room 0 (the randomizer's images) was
  run once by probe only (`tools/spikes/swap-anywhere/warp_room0_probe.py`: Fusion's new game, the ship lets her down
  at x 1600, she walks); a warp in a boss fight or during the mimic's window (allowed; a restore leaves nothing half
  done, INFERRED from the death path).
- **Seen, not investigated:** after Soma takes a castle pickup, the menu swap's fade can reach the hand-over with 12-14
  pixels still lit on its last frame (three runs of `warp-start`'s preparatory swaps, and once in `wall_probe.py` after
  his attacks; `tools/spikes/swap-anywhere/fade_probe.py`). One frame, a few pixels; `swap-menu-castle`'s swaps reach
  black. `warp-start` does not judge those preparatory swaps.

### 14.3 Resources (granted by the coordinating session, 2026-11-26)

`kernel_warp_entry` and `KFRONT_WARP` = 4 (no kernel RAM); `layout.json` front_end `local_warp` 0x7FFB (checked: no
other local index or arrival id uses it; `build_combined` refuses a collision) and `warp_arrival_castle`; the defines
`AOF_LOCAL_WARP` and `AOF_WARP_ARRIVAL_CASTLE`; the read of MARS address 0x087FF014 on MARS bases only; Aria's menu
cursor byte values 8 and 9; new values of `struct Wk`'s `swap` byte in Soma's menu (0x10 WARP shown, 0x20 the
question, 2 the warp chosen). No new patch site, RAM, OBJ tile or palette row (`m3-heroes.md` 6 updated).

### 14.4 Checks and breakages

| Check | What |
|---|---|
| `swap-blocks` | B1 the station: 1/5's shot block broken by Samus, the ball rolled into its place, L's Swap: the block still air, Soma's body in no solid tile; his menu's Swap back: the same for Samus. B2 the castle: 00-35's flagged wall broken: no wall after the swap. B3 05-14: an unflagged wall broken: SWAP dark, A does nothing. B4 power bomb, both shot kinds, both speed kinds, crumble, never-reforming bomb, both bomb chains in 0/7, 0/47, 1/37, 0/17: made air, swapped: still air, each room's control block of the same kind untouched |
| `warp-start` | V1 castle: Soma saves at 00-36's statue, takes 00-05's pickup (flag 17), swaps to Samus; SWAP, RIGHT: WARP (also in a boss fight), A asks, B back, A, A: Samus in 00-00, the pickup's flag clear, one save, the live block naming Samus, still 60 frames. V2 castle never saved: the pickup taken, Soma's warp: 00-00, its flag clear, no save. V3 station: Samus saves at 1/1, takes 1/5's Energy Tank (199), L's Warp: at MARS's start, maximum energy 99, after the loading animation she walks; 1/5 again: the tank lies there (clip 0x62). V4 the tank again, L's Swap to Soma, his WARP: Soma at the start, 99, the tank there again |
| `swap-menu-moving` | M4: the live copy M2's swap stored while Soma walked holds velocity 0 on the chip; Samus's L warp: still at MARS's start |
| `swap-menu-station` D | Samus's Warp hands over to `KERNEL_LOCAL_WARP` |
| `swap-menu-rules` R2 | rule never: row 19 holds WARP alone |

Breakages (`AOF_SWAP_MENU_MUTATE=NAME`), each run on its check, each FAIL (VERIFIED, 2026-11-26):

| Breakage | What it breaks | Fails (the first problems) |
|---|---|---|
| `swap-blocks-back` (FUSION_MUT_SWAP_BLOCKS_BACK) | nothing kept | swap-blocks B1 (the block 0x5B back under Soma, Samus unable to roll out), B4 (every room) |
| `wall-refusal-off` (ARIA_MUT_WALL_REFUSAL_OFF) | the castle's swap not refused with an unflagged wall broken | swap-blocks B3 |
| `store-keeps-motion` (FUSION_MUT_STORE_KEEPS_MOTION) | the copy stored with the motion | swap-menu-moving M4 (velocity -48 on the chip) |
| `warp-no-restore` (KERNEL_MUT_WARP_NO_RESTORE) | the checkpoint not restored | warp-start V1 and V2 (the pickup's flag still set), V3 and V4 (maximum energy 199, the tank not back) |
| `warp-checkpoint-hero` (KERNEL_MUT_WARP_CHECKPOINT_HERO) | the checkpoint's hero comes back | warp-start V1 (Soma in 00-00 for Samus), V4 (Samus for Soma) |
| `warp-in-place` (ARIA_MUT_WARP_IN_PLACE) | the castle's warp enters the resume | warp-start V1 (entry 0xFFFD, Samus at 00-36's save spot), V2 (the kernel's screen: no live copy to resume) |
| `warp-no-entry-aria` (ARIA_MUT_WARP_NO_ENTRY) | no WARP in the castle | warp-start V1 (RIGHT leaves SWAP; no hand-over) |
| `warp-no-start` (FUSION_MUT_WARP_NO_START) | MARS's StartingLocation not written | warp-start V3 and V4 (at 1/1's save pad, 608, 649) |
| `warp-mars` (FUSION_MUT_WARP_MARS) | Samus's L warp MARS's own reload | warp-start V3 (no hand-over) |
| `warp-no-entry-soma` (SOMA_MUT_WARP_NO_ENTRY) | no WARP in his menu | warp-start V4 (RIGHT leaves SWAP; the swap's entry 0x7FFD instead) |

**Runs on the code of this section** (VERIFIED, 2026-11-26): `warp-start`, `swap-blocks`, `swap-menu-castle`,
`-station`, `-rules`, `-window`, `-moving`, `swap-heal`, `swap-lr`, `swap-statue`, `-never`, `-mars`, `swap-station`,
`-mars`, `swap-first-station-mars`, `ship-prompt`, `ship-landing` PASS, with the checks at risk from the shared changes
(the kernel's entries and token, Fusion's fresh start moved into `new_file_state`, the stored copy's motion):
`adventure`, `adventure-mars`, `adventure-station`, `heroes`, `heroes-mars`, `crossing-progress`, `save-ownership`,
`fusion-checkpoint-mars`, `mars-open`, `samus-mode`, `soma-mode`. `make test-unit`: 459 tests OK (1 expected failure).
The full suite was not run (lane I's).

