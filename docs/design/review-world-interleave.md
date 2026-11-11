# Review: "Making the two maps one interleaved world"

Reviewed document: `docs/design/feasibility-world-interleave.md` (key `world-interleave`). Date: 2026-11-10.
Role: adversarial reviewer. I did not edit the study.

Tags: **VERIFIED** means measured in this review, or read at the cited source. **INFERRED** means reasoned from verified facts.
**ASSUMED** means not checked.

Review scripts are in `tools/spikes/world-interleave-review/`. Outputs (git-ignored) are in `build/world-interleave-review/`.
Every run was a single process, one at a time. Each emulator run took under 60 s, and each script run under 1 s.

| Script | What it does |
|---|---|
| `fusion_clip.py` | Decodes Fusion clipdata (RLE, two byte planes) and prints the block grid around a door. Decoding is self-consistent: 0x10 is solid, 0x00 is air, 0x20 is the door trigger, and 0x30 is the hatch column |
| `fusion_hatch_promote.py` (R2) | Retypes a lockable hatch door to an area connection (`--control` runs the same route without the retype) |
| `fusion_promote_pool.py` (R4) | Splits the 257 "promotable" Fusion pairs by hatch type and by contact with event-variant doors |
| `aria_trooms.py` (R3) | Counts every entity, of every type, in the transition rooms and their neighbours |
| `aria_multidoor.py`, `aria_nonbridge_list.py` (R5) | Expose how E4 counts Aria pairs |
| `cycle_rank.py` (R6) | Computes how many pairs can be cut *at once* in each area |

---

## Verdict

**Holds with changes.** What stands:
- The inventory is right.
- The two measured arrivals (E2, E3) are right.
- The core of the lead's example is right: S1 west tube 1/49/d107 pairs with Dance Hall transition room `03-23` d1, and neither side needs a room edit. Using each engine's own door-load path for the arrival is right.

**Four load-bearing claims are wrong or overstated:**

1. **Promoted Fusion pairs are not shown to be "data only".**
   - E3 retyped an `OPEN_HATCH` door. Its room has no hatch column in clipdata.
   - 125 of the 159 usable promoted candidates are `HATCH_CAN_LOCK` doors with a 0x30 hatch column.
   - A retyped lockable hatch still loads as a closed, solid hatch (R2).
   - MARS retypes only hatchless tube and elevator doors. The study cites it as precedent for hatch doors, and that is wrong.
2. **The pool numbers are inflated.**
   - The "257 Fusion / 65 Aria" non-bridge pairs are counted one at a time. The number that can be cut *at the same time* is the cycle rank: Fusion 88 and Aria 21 at most, before exclusions. Sector 1 can lose at most 3, and Inner Quarters, Castle Corridor, Study, Clock Tower and Forbidden Area 0.
   - The 257 includes 94 pairs that touch event-variant doors, which the study itself excludes.
   - E4 counts Aria double doors twice. All 8 "Dance Hall" pairs are two double-door openings.
3. **"Arrival is free for any character that can walk" is not established for Soma.**
   - Every one of the 12 tube rooms is a 32 px (2-block) corridor (VERIFIED, clipdata).
   - The Soma study itself marks a 32 px corridor as "Tight", with Soma's terrain box unmeasured.
   - If Soma cannot stand in 32 px, every tube-class crossing is Soma-gated, the lead's own example included. That conflicts with "either character can exist ... between worlds at any time".
4. **The Fusion exit hook is placed loosely.**
   - Inside `ConnectionCheckAreaConnection`, after `gCurrentArea` is assigned, the function indexes `sAreaDoorPointers[gCurrentArea]` and calls `PlayRoomMusicTrack(gCurrentArea, …)` (VERIFIED, mf `src/connection.c`).
   - A destination area ≥ 0x80 must therefore be caught *between* the assignment and those reads, with `gCurrentArea` kept valid. It cannot be caught after the function returns.

**Two further problems:**
- **Elevators.** The study quietly narrows the directive by making all elevators Fusion-internal. It missed a cheap mixed pairing (below).
- **Effort.** The estimate (8-12 weeks) is low. The hatch work, the elevator decision and assembly-only hooks (no C compiler here) are unpriced. About 12-18 weeks is more realistic (INFERRED).

---

## Confirmed

| # | Claim | How I checked | Result |
|---|---|---|---|
| C1 | Aria 343 rooms, 725 door records (295 L / 298 R / 65 U / 65 D / 2 interior). 16 transition rooms at `0x0850E968` give 16 links (32 records), all horizontal | Re-ran `connectors.py` into `build/world-interleave-review/rerun/`. Searched the ROM for the literal `0x0850E968` | **VERIFIED.** Identical output. The literal sits at `0x080017DC` and `0x080017FC` only, inside a routine at about `0x080017A0`. That routine reads map-tile metadata `0x08116650` and returns 1 if a room is in the list (disassembled), so the list is a map/room-class lookup |
| C2 | Transition rooms have 0 enemies and 0 specials | `aria_trooms.py` counts **all** entity types, not only type 1 | **VERIFIED, and stronger:** all 16 transition rooms have an empty entity list (no candles, pickups or objects). All 32 neighbours hold a special 0x00 object, which DSVEdit names `WOODEN_DOOR_SUBTYPE` (`constants/aos_constants.rb:102`). None holds 0x02 |
| C3 | Aria arrival: camera = destination + (0,48); player x 4 or 236; y carried over; MenuState 3 lasts 11-15 frames | Read `build/world-interleave/e2-aria-dance-hall-arrival.json` against the door records | VERIFIED for the three doors. Example: `03-23` d1 has destination (0,256) and the camera was (0,304). y stayed 111 even across a 1x2 room (`04-03` camera y 304). The trigger frame still has the old room pointer, so a hook at MenuState 3 runs before the room swap |
| C4 | Fusion has 382 rooms; room table at `0x0879B8BC`; the width and height bytes of clip and BG1 agree | Re-ran E1 | VERIFIED. The assertion passes for all 382 rooms |
| C5 | Fusion has 17 area connections: 6 MARS tubes, AQA-ARC, 3 one-block passages, 7 elevators, giving 10 horizontal links | E1 re-run. Decoded the clipdata of all six one-block ends and four tube rooms (`fusion_clip.py`) | VERIFIED. **Upgrade:** the one-block passages are 1-block-tall (16 px) corridors, solid above and below (MD/55/d127, MD/68/d156, MD/62/d143, S2/24/d55, S2/36/d83, S6/22/d45), so the study's INFERRED becomes VERIFIED. MD/55 and MD/62 also hold non-air, non-solid blocks (0x5B, 0x59) in or beside the passage. These are probably breakable blocks, i.e. item gates (INFERRED, not decoded) |
| C6 | 54 `LOAD_EVENT_BASED_ROOM` doors, not 33. The 60 `sEventBasedConnections` entries cover exactly the 54 flagged source doors | Counted from the re-run JSON | VERIFIED: MD 18, S2 13, S3 6, S5 14, S6 3. The set of flagged doors equals the set of event-connection sources. `gameplay-loops.md` lines 228 and 589 and `feasibility-randomizer-core.md` lines 253 and 266 carry the wrong 33 |
| C7 | E3: retyping a door to 0x51 plus one `sAreaConnections` entry delivers Samus to S1/49/d107 with the SRX banner | Read the JSON and the screenshot. Arithmetic: y = (8+1)·64 − 1 = 575 | VERIFIED for a **hatchless** source door (see R-a) |
| C8 | Tube rooms: 19x14, the tube on one edge and a `HATCH_CAN_LOCK` on the other | Clipdata of 1/48, 1/49, 2/52 and 3/38 | VERIFIED. Each is a 2-block-tall corridor between the tube trigger and a 4-block hatch alcove with a 0x30 hatch column |
| C9 | The lead's example is facing-correct as S1 west tube ↔ `03-23` d1. Its orphan ends (PYR 3/38/d86, walk right ↔ IQ `04-03` d1, walk left) also pair | Door sides from E1 | VERIFIED. It is also consistent with `gameplay-loops.md` line 207 ("Walk out of the Dance Hall's east door and you are in the SRX tube"): DH to S1 is walk-right and S1 to DH is walk-left |
| C10 | MARS repoints `sAreaConnections` with 8 spare entries (pointer `0x0806945C`) | WebFetch of MARS `mf/connections.py` | VERIFIED: `ac_data += bytearray(8 * 3)` |

## Refuted

### R-a. "Converting a door to `AREA_CONNECTION` type is proven to work as pure data (E3)", and so "promote about 6 interior pairs, data only"

- **E3's source door had no hatch.** MD/0/d1 is `OPEN_HATCH` (0x13), and its clipdata shows no 0x30 column; only the 0x20 trigger is there (VERIFIED).
- **Lockable hatches carry a hatch column.** `HATCH_CAN_LOCK` doors such as MD/2/d5 and S1/49/d105 have a 4-block 0x30 column in clipdata (VERIFIED).
- **R2 (`fusion_hatch_promote.py`).** I delivered Samus next to MD/2/d5 from a fresh room load, retyped d5 to 0x11 the way MARS retypes (high nibble kept, dstDoor 107), and added `(0,5,1)` in the spare slot.
  - The hatch loads drawn and solid, and Samus stops at x = 286 qpx in front of it for 900 frames of held LEFT. Firing does not open it, and the area connection never fires (`r2-hatch-promote-retype.json`, `r2-shot-retype.png`).
  - **Limit:** the unretyped control also stays shut after firing (`r2-hatch-promote-control.json`). In that savestate (event 0) the hatch is probably locked, or the shot did not register. So R2 shows that the retype leaves a closed solid hatch. It does **not** show whether a retyped hatch can ever be opened.
- **MARS is not a precedent.** `connect_doors` retypes only the doors handed to it, which are the tube and elevator doors (all hatchless), and it never touches clipdata (VERIFIED, WebFetch). The study's "MARS's `connect_doors` already does this for cross-area pairs" does not cover hatch doors.

**Consequence.** A promoted lockable-hatch pair needs one of two things:
- a clipdata and BG1 edit that removes or opens the hatch (a room edit);
- code that spawns a hatch for an area-connection door.

Neither is "data only". Only the 34 hatchless candidates (below) are data-only candidates, and S1 has none.

### R-b. "Fusion has 257 and Aria 65 horizontal door pairs that ... can be cut into cross-game ends", used as supply

Each pair is non-bridge **on its own**. Cutting one changes the others. The number of openings that can be cut *simultaneously* with the area still connected is the cycle rank E − V + C (`cycle_rank.py`, VERIFIED arithmetic on the study's JSON).

| | Cycle rank, all orientations, before any exclusion |
|---|---|
| Fusion | MD 26 (and MD is already 2 components without its area connections), S1 **3**, S2 18, S3 9, S4 10, S5 16, S6 6. **Total 88** |
| Aria | Chapel 3, Dance Hall 2, Floating Garden 7, Reservoir 4, Arena 1, Top Floor 4, the other six 0. **Total 21** |

R4 (`fusion_promote_pool.py`) splits the 257:

| Group | Pairs |
|---|---|
| Touch a `LOAD_EVENT_BASED_ROOM` door or an event target (the study's own exclusion) | 94 |
| Not mutual | 4 |
| Clean, with a lockable hatch | 125 |
| **Clean and hatchless** | **34** (MD 12, S1 **0**, S2 8, S3 4, S4 6, S5 3, S6 1) |

On the Aria side, E4 keys a door with no unique return door to itself. So each of the two Dance Hall double-door openings (`03-06`↔`03-24`, `03-06`↔`03-25`) is counted 4 times: **all 8 Dance Hall "pairs" are 2 double doors.** Floating Garden's 16 likewise includes 4 double doors counted twice and 3 one-way doors (`aria_nonbridge_list.py`, `aria_multidoor.py`).

**The study's actual request is about 6 pairs, which the cycle ranks can still supply.** But:
- S1's "+2 ends" must come from a lockable-hatch pair (a room edit by R-a);
- the "257" and "65" must not go into the architecture as supply figures.

### R-c. "This satisfies `arrival_free` by construction for any character that can walk"

- **VERIFIED:** each tube room's walkable path is a 32 px corridor about 11 blocks long (for example, 1/49 rows 7-8 between solid rows 6 and 9).
- **The Soma study disagrees:** `feasibility-soma-in-fusion.md` line 210 rates "2-block corridor (32 px): Tight; if the terrain head-check is above 32 px, Soma must crouch-walk or slide", and `review-soma-in-fusion.md` N3 leaves the terrain box unmeasured.
- **So the claim holds for Samus only.**
  - If Soma does not fit, all 12 tube ends become `requires: slide/bat` for Soma, the lead's example included. Soma could not walk "from Sector 1 through a side tube into the Dance Hall" without a soul.
  - Under the directive, the result is either a room edit of 12 tube rooms or a Soma mechanic. Neither is priced.

### R-d. "Hook right after `ConnectionCheckAreaConnection` sets `gCurrentArea`" as a cheap, well-defined point

- **What the function does next (VERIFIED, mf `src/connection.c` via WebFetch).** After `gCurrentArea = sAreaConnections[i][DESTINATION_AREA]` it:
  1. sets `SUB_GAME_MODE_LOADING_ROOM` and calls `ColorFadingStart(0x6)`;
  2. reads `sAreaDoorPointers[gCurrentArea][gLastDoorUsed]`;
  3. calls `EventCheckPlayCutsceneDuringTransition(pDoor->srcRoom)` and `RoomEffectSetCurrentNavigationRoom(pDoor->srcRoom)`;
  4. calls `PlayRoomMusicTrack(gCurrentArea, …)`.
- **With 0x80+ in `gCurrentArea`, all of these read out of bounds.**
- **What the hook must do.** It is a mid-function patch in an assembly-only toolchain. It must:
  - detect the ≥ 0x80 value before step 2;
  - restore `gCurrentArea`;
  - park the link index elsewhere;
  - still start the fade;
  - return without letting the loading mode run a vanilla room load.

  This is doable, but it is not the "one hook after" the study describes.
- **Other readers not checked.** Whether other code (pause map, minimap, MARS's own patches) iterates `sAreaConnections` by destination area was not checked.

### R-e. "MARS ... 8 extra slots" as enough room

- **Lookups need an entry per door.** `sAreaConnections` is looked up by (srcArea, srcDoor). Every promoted Fusion pair needs **two** new entries, one per end.
- **Six promoted pairs need 12 entries.** MARS reserves 8 (C10), and vanilla has 1 spare.
- **The generator must repoint the table itself** after MARS. The study assumes it appends into MARS's spare slots.

## Not established

- **The black time of a crossing.**
  - The study's "music, camera, the minimap and the native banners already behave correctly from door data" comes from in-engine transitions (E2, E3).
  - No cold-boot arrival was run. The combined-rom review and `architecture.md` §4.1 both call 0.4-0.9 s a guess.
  - The lead's "about a second" is unproven for any link.
- **Whether a retyped lockable hatch can be opened at all,** in any event state (R2 limit), and the lock level of S1/49/d105.
- **Soma's fit in 32 px tube corridors** (R-c), and Samus-in-Aria opening the wooden-door objects (special 0x00) in all 32 neighbours.
- **The Aria exit hook point.** MenuState 3 fires before the room pointer changes (C3), but whether anything reads the vanilla destination header in that frame was not traced. `CheckShouldEnterDoor` 0x08011A44 is still DSV-INFERRED.
- **Aria arrival through the teleport fields (MenuState 8) at x 236, compared with a real door arrival.** E2 measured door arrivals. The study's arrival record would use the teleport path, and that path was used only for a mid-room drop.
- **The Fuse "17th link" explanation (Cemetery split).** Not checked, because Fuse data may not be copied.
- **Whether other code reads `sAreaConnections` destination areas** besides `ConnectionCheckAreaConnection`.
- **Whether vanilla events or MARS's base patch gate the tubes.**
- **The meaning of blocks 0x59 and 0x5B in the Main Deck one-block passages,** and so their item gates.

## Missed risks

1. **Hatch-lock state at arrival is event-driven, not only level-driven.**
   - In the R2 control, a vanilla Main Deck hatch did not open at event 0.
   - Fusion locks hatches by event (`sHatchLockEvents`, `sNavigationRoomHatchLockEvents`, named by the study but not resolved).
   - A crossing that arrives in a room during a lockdown can box in the player. This applies to the tube rooms' own d105-class hatches too: they are the only onward exit from every Fusion tube arrival.
2. **The orphan-end coupling cascades.** Every cross-game link built from a vanilla link leaves two orphan ends that must pair with each other or with something else. Example: PYR tube ↔ IQ `04-03`, which arrives into a room with 3 enemies and no buffer. The study shows one case. With 14-20 crossings, half the arrivals may be "bare" rooms, and the `arrival_free` "by construction" argument covers only the buffer side.
3. **`gCurrentArea` holds an invalid value during the fade** if the hook is placed as written (R-d). Any interrupt-time reader (HUD, minimap, music) would misbehave on hardware even if the emulator test passes.
4. **Sector 1 has the smallest cycle rank (3)** and no hatchless candidate. It is also the lead's named area. Adding S1 ends costs room edits sooner than the study says.
5. **Character gating of the Main Deck.** With all elevators internal and no walkable horizontal ends, the hub touches the castle only through 16 px crawlspaces (morph, or Soma slide/bat), or through room-edited hatches. Soma-only seeds then cannot reach the castle from the hub without a soul.

## Missed alternatives

1. **Mixed-orientation links: a Fusion elevator ↔ an Aria horizontal buffer end.**
   - The rider leaves Fusion in the elevator and arrives walking out of an Aria transition room door. The way back is walking into that door, which arrives standing on the elevator platform. That arrival is native to Fusion: E3-style arrival at the elevator door.
   - This avoids both objections the study raises against elevators: the Aria vertical shaft and the climb-back.
   - It also restores what the directive file lists as an ordinary exit ("an elevator") and the gameplay pitch ("Take the AQA elevator down and the doors open onto the Underground Reservoir", `gameplay-loops.md` line 207).
   - The elevator pose after a warm boot is still to be proven, but that is spike 8's job, not a reason to exclude it.
2. **Restrict data-only promotion to the 34 clean hatchless pairs.** Price lockable-hatch pairs as room edits (hatch removal in clip and BG1, or a gray-hatch rewrite through MARS `door_locks`), and compare that with cloned tube rooms.
3. **A walk-right Dance Hall arrival from the S1 east tube (1/48/d104).** Promote a Dance Hall double-door opening (`03-06`↔`03-24` or `03-25`) through the Aria side table. The study's option B covers this. It is facing-correct and data-only on the Aria side, so "east tube only by turning the player around" is too strong. Only useful if the lead's "walk right from Sector 1" is literal. Ask the lead.
4. **Reuse Aria's own entity-free transition rooms as Fusion-side buffers.** Clone an Aria transition room (study option D, about 1 day) on the bare Aria side of every split link. Plan this as the default fix for orphan ends, not only for IQ `04-03`.

## Required changes to the study

1. **Promoted pairs.**
   - Replace "data only" with "data only for hatchless pairs (34 clean: MD 12, S2 8, S3 4, S4 6, S5 3, S6 1, S1 0); a room edit or hatch code for `HATCH_CAN_LOCK` pairs".
   - Correct the MARS precedent sentence.
   - Move spike 3 (hatch retype from a cold load, plus the lock decode) ahead of any generator work that depends on promoted pairs.
2. **Supply figures.** Report cycle ranks (Fusion 88, Aria 21; S1 3; IQ, CC, Study, CT and FA 0) next to, or instead of, 257 and 65. Fix E4's Aria keying (double doors and one-way doors). Remove the 94 event-touching pairs from the Fusion figure.
3. **`arrival_free`.** Change "for any character that can walk" to "for Samus; Soma pending soma-in-fusion S1 (32 px corridors)". Add a decision row: if Soma does not fit, either tag all tube ends `requires: slide/bat` or budget a room edit to raise the tube corridors.
4. **The Fusion exit hook.**
   - Specify the mid-function interception point: after the `sAreaConnections` lookup and before `sAreaDoorPointers[gCurrentArea]`. `gCurrentArea` must never hold 0x80+ outside the hook.
   - Add a check for other readers of `sAreaConnections`.
5. **The `sAreaConnections` capacity.** Two entries per promoted pair. The generator repoints the table itself after MARS rather than relying on MARS's 8 spare slots.
6. **Elevators.** Add the mixed-orientation elevator option as a candidate and say that excluding elevators narrows the directive's list of ordinary exits. Keep spike 8, but test the mixed form first.
7. **Correct the inherited errors.** Mark the "33" correction as an issue against `gameplay-loops.md` (lines 228 and 589) and `feasibility-randomizer-core.md` (lines 253 and 266). Update `architecture.md` AD-21: "about 10 Fusion links" becomes 10 vanilla horizontal links (4 of them non-buffer or character-gated), plus hatchless promoted pairs.
8. **Effort.** Raise the estimate to about 12-18 engineer-weeks (INFERRED). Add:
   - hatch handling for promoted pairs (1-2 weeks);
   - the mid-function Fusion hook and the arrival hooks in assembly only (no C compiler on the machine);
   - orphan-end buffers (cloned transition rooms, about 1 day each);
   - the elevator decision spike;
   - a Soma tube-fit contingency.
9. **Black time.** State that "native banners, music and camera after a crossing" are measured for in-engine transitions only. Make spike 1's ≤ 1.0 s criterion the gate for the whole recommendation.
