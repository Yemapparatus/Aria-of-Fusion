# M14: the vampire Metroid behind Graham (round R2, batch 16, lane V, 2026-11-27)

Tags: **VERIFIED** (measured or read in this session, and how), **INFERRED**, **ASSUMED**. Addresses are vanilla.

## 1. What the lead asked

`00-lead-directives.md`, 2026-11-27 (playtest notes on release 344b):

> New idea: Always replace the vanilla Black Panther canister behind Graham with an "Evil vampire baby metroid" So if
> the player chooses 5 metroids to win, 5 will be scattered as usual, but they will need 5 + the 1 vampire metroid
> behind Graham to win. Change the colors of this Metroid to look like a little vampire

The entry's Readings: the HUD's and the messages' Metroid count show the total (6); the colours are this lane's
proposal, shown to the lead before release.

**The case of 0 Metroids chosen.** The lead's answer (2026-11-27, relayed by the coordinating session): "Yes, still
needed". With 0 chosen the vampire Metroid alone is needed: N + 1 in every case. One place decides it,
`tools/rando/gen/settings.py` `VAMPIRE_WITH_NONE`.

## 2. The location (VERIFIED)

Fuse's `TopFloor - Boss Black Panther` is `aria.loc.item_66`, entity record 0x08520BB8. Read from the user's ROM
(`tools/aria_doors.py` and the room's entity list):

- The record is in room **09-00**: a room pickup (type 4) of subtype 6 (a blue soul canister), item 3 (Black
  Panther), collected flag 10. Beside it, 0x08520BAC, Dracula's Tunic (Fuse's item_65, flag 55).
- 09-00 has one door, into **09-04**. 09-04 holds enemy 0x6F (Graham, `m14-goal-castle.md` 5.3) and two boss doors
  (special object 2 at x 8 and x 233). So 09-00 is the dead end behind Graham's arena.
- In Fuse's graph both locations are at node `aria:TopFloor/24`, which is also the node of `aria.event.grahm_beat`,
  reached from Graham's node 27 by his fight. So the logic's requirement for the location is Graham beaten.

## 3. The generator (`tools/rando/gen`, `tools/rando/logic/world.py`)

- **The item.** `pool.json` `vampire_metroid`: "Vampire Metroid" at `aria.loc.item_66`. The Item is the world's
  metroid `fusion.Vampire Metroid`, MARS name `INFANT_METROID` (`items.Catalogue.vampire`). It is never in the pool.
- **Outside the fill.** `Catalogue.fixed(settings)` gives `{item_66: the vampire Metroid}`. `fill.Filler` puts it in
  every sweep (`run`) and starts its placement with it, so the fill never places anything there. Black Panther stays
  in the pool like any other soul.
- **The goal.** World setting `vampire_metroid` (the item's id, or None). `_combined_goal` adds the item (owner
  "world") and asks for it in `goal.metroids` with Infant Metroids 1..N. The generator passes it when
  `settings.vampire(s)` holds; with the lead's answer that is always.
- **SeedSpec.** `goal.metroids` = `{"count": N + 1, "required": N + 1, "vampire": "aria.loc.item_66"}` (schema: count
  and required 0-21, `vampire` new; `m14-seedspec.md` 4 and 11). The location's item is the vampire Metroid.
- **Spoiler** (lane R also edits this file). Three small changes in `spoiler.py`:
  - the settings line says "5 Metroids scattered, 6 needed";
  - the goal section adds "The vampire Metroid: TopFloor - Boss Black Panther (behind Graham), one of the 6";
  - the spheres list its location.
  "Every location" shows it by itself.
- **Settings and the page.** `metroids` stays 0-20, the scattered ones. The page's field reads "Infant Metroids
  scattered"; its help names the vampire one, and the line under it shows "Needed in all: 6". The total comes from
  the schema's `total` (`tools/rando/schema.py` `metroids_total`), and `web/app.js` adds it beside the range.
  `index.html` and `heroes.html` name the vampire Metroid in the goal.
- **Patcher.**
  - `compose.castle_doc` gives the castle table "Vampire Metroid" where the seed has it.
  - `goal_fusion` takes counts up to 21.
  - `mars.patch_data` gives MARS's own `required_metroid_count` at most 20, its schema's limit. No code of a seed's
    image reads that byte: its five reads are pointed at our counts (`m14-goal-station.md` 2; VERIFIED by grep of
    mars-fusion-asm, five `ldr =RequiredMetroidCount`).
- **Seed 1** (default settings, `make rando SEED=1` on this branch, after row 13): `AOF1-JUKLNtSprtVRSk41NlGKBQA`.
  Every code changes with the generator's and the patcher's sources. The spoiler: "5 Metroids scattered, 6 needed",
  the vampire Metroid at TopFloor - Boss Black Panther, Black Panther at Spaceboost Alley - Pickup (Power Bomb Tank 2).

## 4. The game

- **The table's id 30** (`tools/samus_pickups.py` `METROID["Vampire Metroid"] = 30`, `src/samus/pickups.c`
  `U_VAMPIRE`). The castle draws it with the infant Metroid's picture (graphic 30). Every take treats it as an infant
  Metroid (`PK_METROID`, and `fr_add_samus` is given 28), for either hero: the foreign record's Metroid count, then
  MARS's count at the next start of Fusion. Its box text id is 0x7F00 + 32 + 30, "Vampire Metroid" (Reading: its own
  name).
- **Its canister.** Flag 10 is a canister, so the item stands in the canister's place from the room's load, as lane
  D's canisters do (`candles.c`).
- **The counts.** The station's goal table gets N + 1 as count and required. MARS's messages and pause screen show
  it, and go mode needs it. Nothing in the castle reads a Metroid count. With N = 5: go mode at 6 (VERIFIED,
  section 6).
- **No new resource:** no RAM, patch site, OBJ tile, palette row or seed-region range. Id 30 uses a row that was free
  in each existing 32-entry table (`sm_pk_rows`, `sm_pk_luts`, `sm_pk_texts_more`).

## 5. The colours (the lead's choice, 2026-11-27: "3: pale, red eyes")

The first proposal (5.1) was mapped into Samus's row 2 and read as a dim purple Metroid. The lead chose the
alternative in exact colours. The coordinating session granted Aria's OBJ palette row 13 in room 09-00 only, while the
vampire Metroid stands there untaken (R2-ram.md). As built (5.3):

- The source palette is the Metroid's own: MARS's palette 1, read from the ROM.
- Some of its indices are replaced by our colours (`VAMPIRE_COLOURS`, 5-bit RGB, committed).
- In 09-00 they are drawn exactly, in row 13.
- Anywhere else, or when row 13 is held, each index is mapped to the nearest colour of Samus's row 2 (`her_row_maps`),
  as every castle item is.

The picture's parts were VERIFIED by drawing each index in its own colour: 9 the dome's outer ring, 8 its inner ring
(around a transparent inside), 7 the darkest, 14 and 15 the nuclei, 12 and 13 the fangs; 2 to 6 the item box, kept.

| Part | Ours (exact, row 13) | Row-2 map (the fallback) |
|---|---|---|
| shell, outer ring (9) | white (31, 31, 31) | (31, 31, 31) |
| inner ring (8) | pale grey-white (24, 25, 26) | (21, 24, 23) |
| inside (7) | dark crimson (14, 0, 4) | (10, 0, 12) |
| nuclei rims (14) | dark red (16, 0, 0) | (10, 0, 12) |
| eyes (15) | red (31, 4, 4) | (31, 9, 9) |
| fangs (13), their shadow (12) | white, grey (14, 14, 16) | (31, 31, 31), (14, 14, 14) |

The ordinary Metroid's map is unchanged (lane G works on a station Metroid's colours; nothing of the station is
touched here).

**Pictures** (from `vampire-metroid`; under `build/test/vampire-metroid/`):

- `V-beside-zoom.png`: the two Metroids side by side, 4 x;
- `V-beside.png`: the vampire Metroid in 09-00 with an ordinary one beside it, Samus playing;
- `M-09-00.png`: the room as Soma sees it.

### 5.1 The coordinating session's look, and the mock (2026-11-27)

The coordinating session's look at 4 x: the vampire Metroid reads as a dim purple Metroid, not as a vampire.

**The mock** (`tools/spikes/vampire-metroid/mock.py`, no game change). It finds the drawn frame in the check's picture:
frame 3 at screen (112, 111), all 141 opaque pixels equal to the castle's map. It redraws that frame in the exact
`VAMPIRE_COLOURS`.

- `build/vampire-metroid/mock-compare-zoom.png`: today's drawing beside the exact colours.
- The two hardly differ. The map's largest error is about 6 of 31 (shell (21, 24, 23) for (24, 26, 26); eyes
  (31, 9, 9) for (31, 8, 8)). So the dim look comes from the choice of colours, not from the row.
- The picture's dome is two rings around a transparent inside: 9 the outer ring, 8 the inner. Index 8 was given dark
  crimson, so the dome reads purple.
- **An alternative** (not built): 9 white, 8 pale grey-white (24, 25, 26), 7 dark crimson (14, 0, 4), eyes red.
  `build/vampire-metroid/mock-alt-compare-zoom.png` shows three panels: today, the alternative mapped to row 2 as the
  castle would draw it (the eyes come out dark purple there), and the alternative in exact colours. It reads as a pale
  Metroid with dark red eyes.

### 5.2 A free OBJ palette row in 09-00 (measured; row 13 granted and taken, 5.3)

`tools/spikes/vampire-metroid/rows.py`, for each hero:

- the hero reaches 09-00 as the check does;
- with the item still there, 480 frames: still, B taps (shots or swings), A taps (jumps), R+B taps;
- every frame: the OBJ palette row of every OAM entry drawn on the screen;
- every 20 frames: the hardware rows and Aria's buffer.

Results (`build/vampire-metroid/rows-samus.json`, `rows-soma.json`):

| Hero | Rows drawn with | Rows changed | Rows all zero |
|---|---|---|---|
| Samus | 0, 1, 2, 5, 7, 15 | none | 13 |
| Soma | 0, 1, 2, 3, 7 | 1 | 5, 11, 12, 13, 15 |

- Neither drawn with nor changed, for both heroes: rows 4, 6, 8-14.
- Several are claimed elsewhere: 6 is Aria's effects row; 14 is Samus's frozen row and the save statue's; 8-13 are
  Aria's graphics slots' rows (8 + slot), and 09-00 loads none.
- **Row 13** is all zero and drawn with by nothing, for both heroes.

**Extended for the grant's first condition** (2026-11-27; `rows.py samus|soma canister`):

- The image is built with `SM_PK_MUT_VAMPIRE_ROW2`, so row 13 is left to Aria and only the others are measured.
- The seed is changed so that 09-00's other pickup (x 64) is an Aria red soul canister (Zombie Soldier's, swapped in
  from `aria.loc.item_00`).
- Every frame, Aria's slot 5 (row 13's) is read from its OBJ slot table, beside the OAM rows. Every 20 frames, the base
  copy is read too.
- **Samus:** her shots break the canister and its soul is taken. Rows drawn with: 0, 1, 2, 5, 6, 7, 8, 15.
- **Soma:**
  - red souls by UP+B, 120 frames each: Skeleton (bones seen), Axe Armor, Killer Doll;
  - blue souls by R, 160 frames each: Imp, Death;
  - then put beside the canister: his swings break it ("Zombie Soldier", its box seen).
  - Rows drawn with: 0, 1, 2, 3, 7, 8.
  - The pictures were looked at (`build/vampire-metroid/rows-soma-sheet.png`). Whether Imp and Death were out is not
    clear from them.
- **Both:** slot 5 never in use. Row 13 never drawn with, and zero in the base copy throughout.

### 5.3 As built (`src/samus/pickups.c` `vamp_row`; granted row 13)

- Each frame the vampire Metroid's update asks whether row 13 is free. It is free when all of these hold:
  - the room is 09-00;
  - Aria's slot 5 is not in use in its OBJ slot table (0x02012FF0);
  - row 13 of Aria's base copy (0x02011DDC) is all zero, or already its own.
- When the row is free:
  - its exact colours (`sm_pk_vampire_pal`, emitted by `tools/samus_pickups.py` before the table's one variable-length
    list, so its label never moves) are written into the base copy, the made copy (0x020121DC) and the hardware, as
    the ship's rows are;
  - its tiles go into its cache cell unmapped;
  - its entity is drawn with row 13.
- When the row is not free, the row-2 map is used that frame and row 13 is left alone. The entity's row is its +0x5A
  bits 3-6: Aria's `sub_0803B924` sets them only at the frame's first setup (read in cvaos), so a change of row writes
  them.
- Row 13 is zeroed again at its take, and whenever one of our items updates in another room. In a room with none of
  our items, the colours stay in the base copy until a load of slot 5 writes its own. INFERRED harmless: nothing
  draws with row 13 without loading it.
- `make samus-mode` (one-pool off) is byte for byte as before: `f803642b`, VERIFIED before and after.

## 6. Checks and tests (VERIFIED, run 2026-11-27)

**`vampire-metroid`** (`tools/emu_checks/vampire_metroid.py`): seed 1's own image (`rando_build`) with the hero
probe. PASS, about 46 s for both sessions; the tracer's limit is 120 s.

**The real walk** (since 2026-11-27, the coordinating session's request). Each session:

- New as Soma, then Samus made the hero by the probe.
- **Graham beaten for real**, as `goal-graham` does it:
  - Samus fights him with Wide, Plasma and Wave written into her beams. The new seed's plain beam did not beat him in
    2600 frames.
  - The seed's three souls are equipped.
  - His fight is shortened: his HP written down, his second form's parts put into their death states.
  - His true ending's scene is played to its end: boss flag bit 0, event 58, world flag bit 0.
- For Soma, the lead's swap (L and R held) in place: 79 frames, his update in slot 0.
- The walk: LEFT with A every 40 frames. 09-04's left door is above the top of its stairs, and both heroes stop at x 23
  walking. In play in 09-00 after 133 frames (Samus) and 122 (Soma).

Then Samus:

- 09-00's canister is our item;
- the colours: no green pixel around it, pale and red ones; the ordinary Metroid beside it is green;
- R: row 13 holds its exact colours in the base copy, the made copy and the hardware; the OAM entries over it use row
  13, the ordinary one's row 2;
- her take: the foreign record's Metroid count 0 -> 1, flag 10 set, and row 13 zero again;
- **Aria's item box drawn with 0x7F3E, "Vampire Metroid"** (`T-box.png`);
- on the station: MARS's count 1, both counts 6 (Graham's real defeat set world flag bit 0);
- MARS's count 5: no SA-X boss in the Operations Deck; 6: the SA-X boss.

Soma: the same take, count and box (`M-box.png`). Every chip store is owned in both sessions. Before his take, H (the
grant's second condition):

- row 13 is his as R;
- another's colours written into row 13's base copy: within 3 frames it uses row 2, and those colours are kept;
- row 13 zeroed and Aria's slot 5 marked in use: row 2, and nothing is written into row 13;
- slot 5 freed: row 13 with its colours again.

**Aria's area banner.** On entering 09-00, even from 09-04 after the fight, Aria shows "Top Floor" and holds the
room's entities for about 190 frames. A drop is not set up meanwhile, and a take came no sooner (measured). The check
waits 220 frames. It is Aria's own; nothing of ours.

Breakages (rerun on the real walk):

| Breakage | Result |
|---|---|
| `VAMPIRE_MUTATE=uncounted` (`SM_PK_MUT_VAMPIRE_UNCOUNTED`) | FAIL at T, S and M (counts 0) |
| `VAMPIRE_MUTATE=row2` (`SM_PK_MUT_VAMPIRE_ROW2`: the row-2 map always) | FAIL at R and H |
| `SAMUS_PICKUPS_MUTATE=vampire-green` | FAIL at V (green pixels) |

**The shortcuts tried first** (`tools/spikes/vampire-metroid/probe.py`, `walk.py`; given up for the real walk):

- Aria's room request straight into 09-00, or 09-01, never ends its room transition (sub-state 3 for 600 frames).
- A request into 09-04 with Graham's boss flag and event 58 written by hand finishes, but Graham still stands there,
  his scene holds the hero, and the left door stays shut.
- At the door's very edge (x 2, y 120) the hero went through. At y 150 Samus came into 09-00 inside its floor and fell
  into a transition that never ended.
- On that way in, Aria's item box never showed, for any item of ours. On the real walk it does.

`seed-castle-boxes` also takes kind 30. In the Castle Corridor the box is drawn whole for both heroes: 71 px, 9 tiles,
ink in the last.

**Unit tests:**

- `test_rando.TestVampire`:
  - `test_behind_graham_in_every_seed` (seeds 1 and 2, and Soma alone 0), breakage `vampire_in_pool`;
  - `test_go_mode_needs_it_and_it_is_behind_graham`, breakage `vampire_uncounted`;
  - `test_none_chosen`, breakage `vampire_not_alone`.
- `test_patch.VampireTableTest`: table flag 10 = 30, the drawn colours, the goal table 6, MARS 20 at 21. Breakage
  `SAMUS_PICKUPS_MUTATE=vampire-green`.
- `test_web.Schema.test_metroids_in_all`.

Each breakage was run and seen failing.

**Changed for it:**

- `goal-gomode` now reads the seed's count (6) instead of 5;
- `test_pool_and_placement` counts the placed vampire;
- `m14-seedspec.md`'s schema.

Run and PASS on this branch:

- goal-gomode, goal-metroid-text, goal-destruct, goal-mimic;
- foreign-metroid, foreign-castle, foreign-canister;
- seed-castle-boxes, seed-station-pictures, compass;
- rando-equal, rando-boot.

## 7. Not done

- Graham's fight is shortened, and fought by Samus, with beams written. A full fight, and Soma fighting him, were not
  run; his walk follows the swap.
- Row 13 in a room with none of our items keeps the colours until slot 5 loads (5.3; INFERRED harmless).
- The station's message after the last Metroid when the vampire one comes last. It is drained at the next start of
  Fusion, so the station's next Metroid message counts it (INFERRED, `m14-goal-station.md` 12).
