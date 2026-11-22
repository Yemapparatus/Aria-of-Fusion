# M14: the goal on the station side (round R2, lane GF, 2026-11-22)

The combined randomizer's goal (`m14-randomizer.md` 6) as the station runs it: go mode on Graham and every Metroid,
the destruct sequence as the point of no return, the flight after the Omega with the station falling, and Mina's and
Arikado's way back to the station outside the playtest mode. The castle's side (the books, Graham, Arikado's message,
the sealed room before Julius and the landing there) is lane GA's; the mimic fight itself (the SA-X, or Soma's SO-X)
is lane SX's. The lanes and resources of the round are in the coordinating session's notes (`R2-ram.md`).

Tags: **VERIFIED** (measured or read in this session, and how), **INFERRED**, **ASSUMED**.

## 1. What the lead asked

- 2026-11-21, the goal: "Either Graham or the Metroid hunt can come first or be intermixed, and the Mimic fight
  go-mode will not trigger until both and all are finished". And: "The player will not be able to return to the rest
  of the Garden, castle, or station, once they've initiated the destruct sequence on the station".
- 2026-11-21, option B: no save and no swap from the destruct sequence until the Omega is defeated. "MARS has
  changed it so the countdown starts in the Omega room now, we're keeping that."
- 2026-11-22: "the flight after the Omega also shows the station falling".
- The coordinating session (R2 brief): go mode replaces MARS's Metroid count alone; world flag bit 1 at the destruct
  sequence, bit 2 at the flight; Mina's and Arikado's way back and the ship's release out of group `samus-mode`
  (`m14-integration.md` 4.5). It added (2026-11-22, from lane SX's SO-X design): the generator must not let the way
  from the mimic fight to the Omega need Soma's red, blue or yellow souls, which the SO-X takes until the Omega.
- 2026-11-22 (`00-lead-directives.md`, m1 4fc5251): "You shouldn't be able to swap characters between the SA-X/SO-X
  and Omega fights". The coordinating session's brief: world flag bit 3 when the mimic is beaten, and no Swap offered
  from then until the Omega (stations, the ship before the Omega, Aria's statues); saving keeps its rules; the ship
  after the Omega still offers Swap; in the generator the hero who fights the mimic is the hero at the Omega.

## 2. Go mode on Graham and every Metroid

**MARS's go mode** is its Metroid count alone. VERIFIED by reading mars-fusion-asm: `CheckEvent` case 0x63
(`nonlinear/room-states.s`) compares `PermanentUpgrades_InfantMetroids` with the byte at `RequiredMetroidCount`. That
gives the Operations Deck's go-mode spriteset and room state and, through `CheckEvent(Event_GoMode)`, the go-mode music
(`music.s`) and a check in `tank-majors.s`. `@CheckSaxShouldSpawn` (`bosses.s`, called at MARS address 0x0801A916)
compares the same two for the SA-X boss. Three more reads only show the count: the Metroid pickup's message (`common.s`,
`messages.s`) and the pause screen (`item-select.s`).

**Built** (`src/fusion/gomode.c`):

- The five literal-pool words that hold `RequiredMetroidCount`'s address were round 6's patches for the playtest images.
  They are now in every image with `AOF_GOAL_FUSION`:
  - the two go-mode reads (0x08087B98, 0x08081544) point at `fusion_goal_required`;
  - the three displays (0x08083DD0, 0x08079718, 0x0807E700) point at `fusion_goal_shown`.
- `fusion_goal_required` holds the seed's required count once Graham is defeated (world flag bit 0, set by lane GA),
  or when the seed does not ask for him. Otherwise it holds 0xFF, which no count reaches: the count is a byte of at most
  20, and both reads compare the two as values 0-255 in registers (INFERRED from the code read above).
- `fusion_goal_shown` holds the seed's required count, so the station never shows 255.
- `fusion_arrive` sets both bytes first, at every Fusion start-up with an entry: a crossing, Continue, a swap's
  re-entry, New. Graham can only be defeated in the castle, so the condition cannot change while the hero is on the
  station.
- The SO-X fight reads the same bytes, so go mode is one rule for both heroes.

**The table** `station_goal`, 0x097EC000-0x097EC0FF in lane P's seed region, is written by
`tools/rando/patch/goal_fusion.py` (pure Python, standard library; listed in `TABLES`). Its bytes:

- +0: version 1.
- +1: flags. Bit 0 (`AOF_SEED_GOAL_GRAHAM`) means Graham's defeat is required too.
- +2: the seed's Metroid count.
- +3: the Metroids required.
- The rest is 0.

The code reads the table through `AOF_SEED_STATION_GOAL_*` (P's FIELDS defines).

- **With a SeedSpec:** the writer takes `goal.metroids.count` and `.required` (0-20, required at most the count) and
  asks for Graham whenever the goal names him (the default goal always does).
- **Without one:** count 0, required 0, Graham not asked. That is the playtest images' rule (the lead, 2026-11-21: "go
  mode without Metroids for both heroes"). `gomode.c`'s old constant `fusion_required_metroids_none` is gone.
- **A table of another version** closes go mode (0xFF).

**Where it is built.** `build_combined.py` defines `AOF_GOAL_FUSION` in every image made from a seed (`--seedspec`) and
in the Samus playtest mode's (`--samus-mode`), on a MARS base. No new build flag.

**Measured** (VERIFIED, check `goal-gomode`, below):

- Go mode shows in the Operations Deck (Main Deck room 13, loaded through its door 27) as the SA-X boss, primary sprite
  0xC0. Without go mode the room holds the missile hatch (0x75).
- With five Metroids and Graham not defeated: required 0xFF, no SA-X boss.
- Graham's bit written and Fusion entered again: required 5.
- With four Metroids: no SA-X boss. With five: the SA-X boss.
- The spike `tools/spikes/goal-station/probe.py gomode` found the observable. The room number stays 13 when the room is
  loaded this way; MARS's room state 0x55 was not seen.

## 3. The world flags and the destruct sequence

**The kernel's world flags** (adopted for every R2 lane by the coordinating session, 2026-11-22):

- `kernel.h`: `KERNEL_WORLD_GRAHAM` 0x01, `KERNEL_WORLD_DESTRUCT` 0x02, `KERNEL_WORLD_FLOWN` 0x04, and (section 8)
  `KERNEL_WORLD_MIMIC` 0x08.
- `kernel_world_flags()` reads byte 0 of the shared block's world row. It reads the copy the hero calls read: the live
  copy if valid, else the committed one. It returns 0 with no block.
- `kernel_world_set(engine, bits)` ORs bits into the live block, made whole first as `kernel_hero_write` does. The
  bits join the checkpoint at the next commit; a death or Continue takes the checkpoint's; New clears them.
- The row is `layout.json` `one_pool` "world" (block offset 0x2A0, 8 bytes). The block is now version 3, used 0x2C0,
  with lane D's `drops_taken` (R2-ram.md's edit, made here identically).
- Only `--one-pool` images have the row. In every other image both calls are inline answers of 0 in `kernel.h`, and
  the kernel holds no code for them. VERIFIED: `make demo` and `make samus-mode` were byte for byte as before this
  change (736119a5, 7635fffb).
- `savelayout.py` models the row: `world_flags`, and `set_world_flags`, which the checks use to stand in for another
  engine's write.

**The destruct sequence.** `OperationsRoomPadStartEscape` (mf `operations_room_pad.c`, 0x08039C1C) sets event 0x67 and
shows message banner 0xB, "Orbit change implemented. Escape the station.". MARS keeps it, changing only its
`EventCheckAdvance` to MARS's `SetEvent` at 0x08039C42 (read in `operations-room.s`). VERIFIED by the spike `probe.py
pad`: the event went 0x66 -> 0x67 on the same frame the banner appeared.

Bit 1 is set at that banner, with no new patch site:

- Lane S2's hook on `TextDrawMessageBanner` (0x080797D0, `swap.c fusion_prompt_text`) calls `fusion_goal_banner` at
  every banner's first stage (7).
- For message 0xB, with the event at 0x67 or later, it sets `KERNEL_WORLD_DESTRUCT` unless it is set already.
- It fires once, at that banner only (VERIFIED, `goal-destruct` B and D and their breakages):
  - another banner first (the Operations Deck save station's prompt, 0xC) leaves the flags 0;
  - the chip's trace shows bit 1 stored into the world byte exactly once, 0 -> 2;
  - breakage `anybanner` (the event and the message not asked) sets it at the save prompt;
  - breakage `again` (called at every stage, the "already set" test dropped) stores it eight times over ten frames.

The bit is in the live block alone until a save, so a death takes it back together with the event (the checkpoint).

## 4. The point of no return

**No save and no swap from the destruct sequence to the Omega.** This is Fusion's own rule at the save pads, and since
R1 the ship offers nothing in that window (`swap.c` `escape_window`). It is lane S2's, kept, and checked by
`ship-prompt` D.

**The station closed.** From event 0x67, every area connection the hero touches leads back to where it was. That
covers a crossing end, or Fusion's own elevator, tube or passage, linked or not:

- `fusion_try_exit` asks `fusion_goal_closed_target`, which names the arrival of that same end (the arrival whose
  area, room and door are the door's).
- The exit then runs as any crossing to that arrival. Fusion hands over to itself and the hero comes back in: an
  elevator rides out and rides back in.
- The Operations Room, the Operations Deck and the docking bay are Main Deck rooms, reached without an area connection
  (INFERRED from `fusion_doors.py room` and Randovania's graph). So the way to the Omega stays open and the hero cannot
  leave the Main Deck.
- No crossing to the castle is possible either. The ship's "To castle" is closed in that window, and the way back
  from the castle is closed from bit 1 on (section 6).

VERIFIED (`goal-destruct` C, the spike `probe.py bounce`):

- After the destruct sequence, the Main Deck end of the Sector 1 elevator is linked by the check's links file to the
  castle's first room. Its ride set `fusion_xing_exit` to 0x10017, its own arrival, and she rode back into Main Deck
  room 28 at event 0x67.
- Breakage `open`: the same ride set 0x18002 and handed over to the castle.

## 5. The flight after the Omega

**Lane S2's flight** (R1, `m14-swap.md` 10.3) ran the departure's cut: Fusion's ending scene with the station's
sprites ended and only the ships flying out. It now runs the ending's first scene whole, as Fusion's own ending does:

- the station falls and strikes SR388 (sub-stage 2);
- the flash;
- the ship's front view, flying from the explosion (sub-stages 6-8);
- the scene's own fade to black (sub-stage 9, held 1.5 s).

When that scene has ended (EndingHandler's `gSubGameMode1` leaves 1, before `EndingInShip` runs a frame), the picture is
already black. The music is stopped and the kernel hands over to `layout.json` `ship.landing_arrival`. Lane GA moves
that arrival to the room before Julius; this code names only the layout entry.

At the flight's first frame, after the live copy and the records are written, `kernel_world_set` writes bits 1 and 2.
The landing's Stay commits them (a statue-like save). The departure ("To castle" before the destruct sequence) keeps
its cut. `MODE_STATE` (0x03006370) gains bit 3, "the flight's scene has been seen".

**Measured** (VERIFIED, `goal-flight`, pictures in `build/test/goal-flight/`):

| | ending frames before the hand-over | frames with the falling station drawn | last sub-stage |
|---|---|---|---|
| The flight | 623 (about 10.4 s) | 189 | 9 |
| Breakage `nostation` (the old cut) | 348 | 0 | 1 |

- The hand-over is judged as a crossing: 28 black frames, then the landing (0x8025) lit.
- The live flags are 6 at the hand-over, and the committed flags are 6 after Stay.
- Looked at: `F-falling-30.png` (the station over SR388), `F-falling-120.png` (its re-entry glow),
  `F-front-view.png` (the ship before the explosion).

## 6. Mina's and Arikado's way back, and the ship's release, outside the playtest mode

- `--ship-depart` (which the randomizer's image takes; `--samus-mode` implies it) now also gives `AOF_WAY_BACK`:
  - `src/aria/mode.c`, "Return to the station?" (or "Go to the station?") at the end of Mina's or Arikado's talk in
    the castle's start, with patch `mode-scene-script`;
  - the ship's release under the hero who arrives there, `crossing.c` `FUSION_MODE_RELEASE` with patch
    `fusion-mode-gunship-release`.
  Both patches name `"define": "AOF_WAY_BACK"`; group `samus-mode` holds no patch now.
- The return arrival moved from `samus_mode.return_arrival` to `layout.json` `ship.return_arrival`, with the same
  value (`fusion:md-docking-bay-ship`).
- **Not offered once the destruct sequence has begun** (world flag bit 1): the talk ends as in vanilla Aria.
  `kernel_world_flags` is asked once, when a talk ends.

VERIFIED:

- `goal-way-back`: in the goal image, which has no playtest mode (`AOF_SAMUS_MODE` 0), Mina's talk ends with the
  question. With bit 1 written, it ends without it (120 quiet frames). Breakage `always` offers it.
- `goal-flight`'s start takes Soma to the station through the question's Yes and the ship's release.

## 7. The logic: Soma's souls between the mimic fight and the Omega

Lane SX's SO-X ending takes Soma's red, blue and yellow souls at the end of the mimic fight, until the Omega. His
ability souls stay usable, pending the lead's answer. `tools/rando/logic/world.py` `_mimic_route` (lane L's world)
models it:

- **The mimic fight is the sweep's point of no return.** Its edge is "ponr", and the sweep fights it only once
  everything before it is reached.
- **The way from the fight to the Flight Controls is one edge**, from the fight's node. Its requirement is the rooms'
  own chain read from Randovania's graph: the hatch, the SA-X's event, the Operations Room's level-0 door. The chain
  must be found, or the world refuses to load.
- **Soma passes that edge, and the next one to the escape, without his red, blue and yellow souls** (`souls_taken`:
  `edge_cost` counts Fuse's codes 0x500-0x7FF as not held).
- **The Operations Room is reached only that way.** After the fight only the finale's nodes are walked, so the logic
  counts no swap and no pickup between the fight and the destruct sequence, though the game allows both: it asks less
  of a seed, never more.
- **The Omega's own fight is left as Randovania has it.** The SO-X gives the souls back during it (lane SX's design).

VERIFIED (unit tests):

- `test_rando_logic` `test_souls_taken_from_the_mimic_to_the_destruct`: the repository's way needs no soul (Soma alone
  wins with everything). A world whose way also needs the Missiles (his red soul 0x520) is lost by Soma alone and won
  by Samus.
- `test_rando` `test_mimic_route_without_souls_refused`: such a world makes the generator refuse seed 0 for Soma alone
  (swap rule never).
- Breakage `AOF_RANDO_MUTATE=souls_kept` fails both.
- Seed 1's SeedSpec is unchanged (b24ecb2d).

## 8. No swap from the mimic's defeat to the Omega's (the lead, 2026-11-22)

**The mimic's defeat.** MARS records it as its story flag `SaxDefeated`: MiscProgress +0x0C bit 8, MARS RAM 0x030006B8.
VERIFIED by reading `bosses.s` `@SetSaxDefeatedFlag`, which MARS puts at 0x0802DF90 in place of vanilla's
`EventCheckAdvance(EVENT_SA_X_DEFEATED)` in `BeamCoreXFlee` (mf `beam_core_x.c`: the blue core X's flight, Fusion's own
step after the SA-X boss).

- No message banner follows it (read), so there is no banner to hook as for the destruct sequence.
- The flag is Fusion's own state, saved and restored with its file, so the station asks it where a swap could be
  offered.
- With Soma as the hero the mimic ends through Fusion's own `SaXBoss` and core X (the Soma unit's `soma-sax-boss`
  keeps the defeat path Fusion's; `m3-heroes.md` 6). INFERRED: the flag is set the same way. Lane SX's SO-X ending
  changes what the core X does to Soma; it is ASSUMED to end through the same flight.

**World flag bit 3** (`KERNEL_WORLD_MIMIC` 0x08, `gomode.c` `fusion_goal_mimic_seen`) is set the first time the flag is
seen:

- at a prompt that could offer a swap;
- at every write of Fusion's live copy (`crossing.c` `fusion_store_live`: a crossing, a swap, the ship's departure,
  the flight).

So the bit is in the live block before the hero can be anywhere else. The chip is read only once the flag is set.

**No Swap from then until event 0x6C** (the Omega defeated):

- **The stations:** Fusion's own "Save?" (swap.c's kind 0), as with the swap rule "never".
- **The ship before the Omega:** "Save, or go to the castle?" (kind 4), whose Swap is gone; "To castle" stays.
- **Aria's statues** (`src/aria/swap.c` `swap_offered`, a small marked change to R1 lane S's file): their own Save
  prompt while bit 3 is set and bit 2 (the flight after the Omega) is not. In images without the world row the test
  folds away: `make demo` and `demo-mars` are unchanged (fa359a15, 825d55cb).
- **Saving keeps its rules:** allowed until the destruct sequence, off from it to the Omega.
- **The ship after the Omega still offers Swap:** the landing's question (`aria_landing_frame`) is not gated.

**The generator:** the hero who fights the mimic is the hero at the Omega. The sweep's phase after the mimic (section
7) walks only the finale's nodes, whose first save is the ship after the Omega, so no swap is counted between the two
fights.

VERIFIED:

- `goal-mimic`: before the flag, the Operations Deck's station offers Save / Swap / Cancel (three places). After it:
  - Fusion's own Yes / No (places 54 and 150), with bit 3 in the live block;
  - the ship "Save, or go to the castle?" with two places (picture `S2-ship.png`);
  - with bit 3 written, statue 00-36 asks its own "Save the game?" (`A1-statue.png`); with bit 2 too, ours again.
- `goal-flight`, with the flag set before the Omega: the flags are 14 at the flight, and the landing's question
  offers Swap (the cursor goes onto it and back).
- Unit test `test_mimic_fighter_fights_the_omega`: a world where only Samus can fight the mimic and only Soma can beat
  the Omega is lost with the save-room swap; it is won when Samus can do both. Mutation `mimic_swap` (a swap at the
  fight) fails it.

## 9. Checks and breakages (each run, each breakage seen failing; VERIFIED 2026-11-22)

`tools/emu_checks/goal_station.py` builds the goal image for every check. It has:

- the bare MARS base;
- both hero units and both pickup tables, `--one-pool`, `--ship-depart`;
- the new/continue screen with the hero question, and the playtest mode's two starts;
- seed 1's SeedSpec, made by the generator at check time (Graham and 5 Metroids).

| Check | What (details in the module's docstring) | Breakage (env `GOAL_*_MUTATE`) | Fails at |
|---|---|---|---|
| `goal-gomode` | A the counts 0xFF / 5; G1 5 Metroids, no Graham: no SA-X boss; R Graham's bit, a Fusion entry: 5 / 5; G3 4 Metroids: none; G2 5: the SA-X boss | `nograham` (FUSION_MUT_GOAL_NO_GRAHAM) | A, G1 |
| | | `nometroids` (FUSION_MUT_GOAL_NO_METROIDS) | R, G3 |
| `goal-destruct` | B the save station's prompt (0xC), Cancel: flags 0; D the pad: event 0x67, banner 0xB, bit 1 in the live block alone, stored once; C an elevator ride after it comes back to its own end | `noflag` (FUSION_MUT_NO_DESTRUCT_FLAG) | D |
| | | `anybanner` (FUSION_MUT_DESTRUCT_ANY_BANNER) | B, D (stored at the prompt, not by 0xB) |
| | | `again` (FUSION_MUT_DESTRUCT_EVERY_STAGE) | D (eight stores) |
| | | `open` (FUSION_MUT_PONR_OPEN) | C (to the castle) |
| `goal-flight` | Mina's Yes, the mimic's flag, soma-boss-omega's story; F the falling station, the front view, the hand-over to the landing, live flags 14; L the landing offers Swap; K Stay: committed 14 | `nostation` (FUSION_MUT_FLIGHT_NO_STATION) | F |
| | | `noflown` (FUSION_MUT_NO_FLOWN_FLAG) | F, K (flags 8) |
| `goal-mimic` | S0 the station with Swap; S1 after the mimic's flag Fusion's own Yes/No, bit 3 live; S2 the ship "Save, or go to the castle?"; A1 a statue with bit 3: its own prompt; A2 bits 3 and 2: ours | `station` (FUSION_MUT_MIMIC_SWAP) | S1, S2 |
| | | `noflag3` (FUSION_MUT_NO_MIMIC_FLAG) | S1 |
| | | `statue` (ARIA_MUT_MIMIC_SWAP) | A1 |
| `goal-way-back` | W the question in an image without the playtest mode; X after bit 1: none | `always` (ARIA_MUT_WAY_BACK_ALWAYS) | X |
| unit `test_save` `test_world_flags`, `test_layout_and_header` | the v3 block's parts and defines; the world byte read and written as the kernel does | | |
| unit `test_rando_logic`, `test_rando` | sections 7 and 8 | `souls_kept`, `mimic_swap` | each its tests |
| unit `test_patch` | the writers, `station_goal` among them, in P's small layout | | |

Run times: about 18-26 s each (one tracer session); `goal-mimic` about 47 s (two).

Runs to rely on: each check and breakage above was run singly on the goal image (the first four at e0e971e; after
the mimic lock `goal-mimic` with its three, and `goal-flight` again with its two). `ship-landing` was run too (PASS:
the flight is now 682 ending frames there), and so were the unit tests. The full suite's result is in section 11.

## 10. Resources taken

All granted (R2-ram.md):

- **RAM:** Fusion EWRAM 0x020334F9 `fusion_goal_required` and 0x020334FA `fusion_goal_shown`, in the Fusion unit's own
  slice (`symbols.txt`). The departure's byte 0x03006370 bit 3 (the ship code's own byte).
- **ROM:** the seed table `station_goal` 0x097EC000-0x097EC0FF.
- **Save chip:** world flag bits 1, 2 and 3 (shared block v3 +0x2A0, `--one-pool` images).
- **Patch sites:** none new. The five `fusion-mars-req-metroids-*` words were retargeted. `fusion-mode-gunship-release`
  and `mode-scene-script` moved from group `samus-mode` to `"define": "AOF_WAY_BACK"`.
- **Rows:** in `m3-heroes.md` 6 and `layout.json` (`one_pool`, `ship.return_arrival`, `seed.tables` `station_goal`).
- No OBJ tile, palette row or kernel RAM.

**Images (VERIFIED, built at this branch):**

| Image | SHA-1 | Note |
|---|---|---|
| `make samus-mode` | a0d4677a7ec0ba8f83e5dd6b90bbc0f143c09690 | |
| `make demo` | fa359a151a3fec978ce005c2b3bed7d122e40d10 | Lane P's 157cdc80 plus this table's 256 bytes in the seed region. VERIFIED: with the table's bytes set back to the fill, its SHA-1 is P's |
| `make demo-mars` | 825d55cb3e8adbbcf9fb76a4dac8714d2bada16e | P's 61c787df the same way |

## 11. The suite

See the final report: `make test JOBS=10` at the branch's head.

## 12. Not done, and limits

- **MARS's total.** The Metroid message's "the last Infant Metroid" uses MARS's own `TotalMetroidCount`, which MARS's
  patcher never writes (only the required count; VERIFIED, `mars-patcher-py` `set_required_metroid_count`). For a
  seed whose count is not 5, that message comes at the wrong Metroid. The table holds the count. A sixth literal
  (`common.s`'s `ldr r1, =TotalMetroidCount`) pointed at it would fix it: a new site, for lane P's MARS writes or a
  grant.
- **The message after the last Metroid** says "Return to Operations Deck." even when Graham is still to be beaten
  (question 1).
- **A bounce after the Omega.** The closure also applies after event 0x6C, while MARS's countdown runs. A re-entry
  through the live copy may not keep the escape timer (`m14-swap.md` 5.4, ASSUMED). It is not measured; the hero is
  then in the Omega's room with the ship. INFERRED: no area connection lies between them.
- **The way back's arrival during lane GA's sealed finale** was not run: the bit refuses it there.
- **Graham's bit in play** was written by the checks as GA's `kernel_world_set` writes it (the live block resealed).
  GA's own write at Graham's defeat is GA's to show.
- **The mimic's defeat in play.** The checks set MARS's flag where the fight would end. A fight played to its end
  (Samus's SA-X or lane SX's SO-X) was not run with the goal image; SX's ending is ASSUMED to keep the core X's flight
  (section 8).

## 13. Questions for the lead

1. **The Metroid message before Graham.** With every Metroid found and Graham not yet defeated, MARS says "Enough
   Infant Metroids found. Return to Operations Deck.", and nothing happens there until Graham falls. Recommendation:
   change that message, in images with the goal, to "Enough Infant Metroids found. Defeat Graham." while Graham is
   still to be beaten. It is the same message slot; the text is data.
2. **"The station is closed"**, read as: from the destruct sequence on, every elevator, tube and passage takes the hero
   back where they were, so only the Main Deck (with the Operations Room, the docking bay and the Omega) can be walked.
   Recommendation: keep it. The alternative is locked doors, which would need room edits.
3. **The flight's length.** Fusion's whole first ending scene (the station falling into SR388, the ship flying from
   the explosion) takes about 10 seconds before the landing. Recommendation: keep it. Shortening it to the impact is a
   one-line change.
