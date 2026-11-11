# Feasibility study: making the two maps one interleaved world

Key: `world-interleave`. Author: bootstrap engineer agent, 2026-11-10.
Inputs read: `00-lead-directives.md`, `feasibility-randomizer-core.md` and `review-randomizer-core.md`, `feasibility-combined-rom.md`,
`gameplay-loops.md` (sections 1, 3.1 and 7), research reports 01, 02, 03, 10, 11 and 13, DSVEdit (MIT) `dsvlib/{room,layer,door,game,map}.rb`
and `constants/aos_constants.rb`, and metroidret/mf (MIT) `include/structs/room.h`, `src/connection.c` and `src/data/connection_data.c`.
I also read MARS (GPL-3.0) `mars_patcher/mf/connections.py` through WebFetch.

Tags: **VERIFIED** means measured in this session or read at the cited source. **INFERRED** means reasoned from verified facts.
**ASSUMED** means not checked.

Scripts are in `tools/spikes/world-interleave/`. Outputs are in `build/world-interleave/` (JSON, PNG and one patched test ROM; all git-ignored).
Room identifiers are written as follows:
- Aria `SS-RR`: DSVEdit sector index and room index within the sector.
- Fusion `area/room/door`: decomp indices, with area 0 = Main Deck and 1-6 = Sectors 1-6.

---

## Verdict and recommendation

**Feasible. The lead's example is a data-only pairing on both sides, and no room edit is needed.**

**The example.** Sector 1's west tube (Fusion 1/r49/d107) pairs with the Dance Hall's east transition room (Aria `03-23`, door 1).
- I measured both halves in the vanilla engines (E2, E3).
- Each engine already performs exactly the arrival the crossing needs, driven by door data alone:
  - Fusion lands Samus in the S1 tube room and shows the "Sector 1 (SRX)" banner.
  - Aria lands Soma at the right edge of `03-23` with the camera at `(dest_x, dest_y + 48)`.
- What is missing is only the part that leaves the game and the warm-boot handoff (combined-ROM study).

Recommendations:

1. **The connector is a buffer room, not a door.** Both games already put a one-screen, walk-through room at every area boundary:
   - Aria has 16 *transition rooms*: 1x1 screens, 0 enemies each, one per inter-sector link (VERIFIED).
   - Fusion has 12 identical 19x14-block *tube rooms*: music track 3, the connection on one edge and a hatch on the other (VERIFIED).

   A cross-game link joins one buffer room to the far side's next room. Arrival is therefore always into an enemy-free room you can walk back out of. This satisfies `arrival_free` by construction for any character that can walk.
2. **Usable pool today (data-only):**
   - Aria: 16 horizontal links, which give 16 walk-left and 16 walk-right ends.
   - Fusion: 10 horizontal links (20 ends):
     - the 6 MARS sector tubes;
     - one AQA-ARC side link that MARS does not list;
     - 3 one-block Main Deck passages, which are character-gated.
   - Fusion's 7 elevators are vertical and stay Fusion-internal at first.

   That pool allows **up to 20 cross-game links** if every Fusion horizontal end crosses, or **14** using the tube-class links only. That is the interleave the lead described, without new hatches.
3. **More Fusion ends: promote existing door pairs instead of building hatches.**
   - Fusion has 257 horizontal door pairs that are not bridges of their sector's room graph (E4). Cutting one leaves the sector connected and turns two doors into two cross-game ends, with data edits only.
   - Converting a door to `AREA_CONNECTION` type is proven to work as pure data (E3).
   - **Recommend about 6 promoted pairs** (2 per under-supplied area, Main Deck first) instead of `gameplay-loops.md`'s "6-10 added side hatches (room edits)". New tube rooms are the fallback, at a few days each.
4. **"Leave this game" is encoded in each engine's existing table:**
   - **Fusion:** an `sAreaConnections` entry whose destination area is ≥ 0x80 (the index into a seed "foreign link" table). One hook after `ConnectionCheckAreaConnection` catches it.
   - **Aria:** a seed side table keyed by door-record address, looked up when MenuState goes to 3. The record's vanilla destination stays in place as a safe fallback.
5. **Pairing rules:** facing must match (walk-left exit to walk-right exit), and both sides must be buffer rooms or promoted pairs with an unlocked arrival hatch. Elevators pair only with elevators. 1-block passages need a morph-capable character. Event-variant doors (54, not 33) and Fusion's Restricted Lab elevator are excluded.
6. **Engines must add:**
   - an exit hook and a door-arrival entry in each engine;
   - a sector-banner trigger after a warm boot;
   - a per-link "world graph" page on both pause screens;
   - sign tiles in tube rooms (MARS already rewrites them).

   Music, camera, the minimap and the native banners already behave correctly from door data (E2, E3).

**Main risks:**
- Fusion hatch lock levels at promoted arrivals. These are not decoded; they are in clipdata.
- The not-yet-built warm-boot kernel, which every crossing depends on.
- Pairing tier: a late area next to an early one.

---

## 1. Connector inventory

Script: `tools/spikes/world-interleave/connectors.py` (about 0.1 s, standard library). Output: `build/world-interleave/aria_connectors.json` and
`fusion_connectors.json`. Both hold identifiers, coordinates and counts only.

### 1.1 Aria (VERIFIED, E1)

| Measure | Value |
|---|---|
| Sectors / rooms / door records | 12 / 343 / 725 |
| Door sides (DSVEdit rule: `x==0xFF` left, `y==0xFF` up, `x==width` right, `y==height` down) | 295 left, 298 right, 65 up, 65 down, 2 interior (`05-05` d2, `09-01` d0) |
| Inter-sector door records | **32 = 16 links**. Every link passes through one transition room |
| Transition-room list | 16 rooms at `0x0850E968` (pointer read at `0x080017DC`). Each is 1x1 screen with one left and one right door, **0 enemies and 0 special objects** |
| Door record fields used | `+0` destination room header, `+4/+5` screen x/y (u8, 0xFF = -1), `+6/+8` s16 extra offsets, `+0A/+0C` destination x/y in pixels |
| Sector music | Table `0x084F106C`, 2 B per sector. Song ids: CC 2, Chapel 8, Study 7, Dance Hall 5, IQ 6, FG 9, CT 1, UR 3, Arena 10, TF 4, FA 11, CR 12 |
| Save / warp rooms | 20 / 8 (special objects 0x1C / 0x1F) |

The 16 inter-sector links:
- "Left" and "Right" are the rooms reached through the transition room's left and right doors.
- Hops are room-graph steps from the transition room to the nearest save or warp room (E4).

| T room | T sector | Map (x,y) | Left neighbour | Right neighbour | Save hops | Warp hops |
|---|---|---|---|---|---|---|
| `09-24` | Top Floor | 32,7 | `09-18` Top Floor | `06-00` Clock Tower | 3 | 6 |
| `06-34` | Clock Tower | 40,7 | `06-11` Clock Tower | `05-10` Floating Garden | 3 | 11 |
| `04-15` | Inner Quarters | 25,13 | `04-19` IQ | `09-10` Top Floor | 8 | 5 |
| `00-29` | Castle Corridor | 28,13 | `09-10` Top Floor | `00-21` CC | 7 | 5 |
| **`03-23`** | **Dance Hall** | 14,14 | **`03-13` Dance Hall** | **`04-03` Inner Quarters** | 3 | 7 |
| `00-34` | Castle Corridor | 19,14 | `00-33` CC | `04-16` IQ | 6 | 5 |
| **`00-07`** | Castle Corridor | 12,15 | **`03-14` Dance Hall** | `00-08` CC | 4 | 7 |
| `00-30` | Castle Corridor | 36,15 | `00-23` CC | `06-33` Clock Tower | 4 | 3 |
| `00-32` | Castle Corridor | 42,17 | `00-26` CC | `01-04` Chapel | 3 | 6 |
| `00-27` | Castle Corridor | 22,20 | `00-19` CC | `05-01` Floating Garden | 3 | 11 |
| `00-04` | Castle Corridor | 6,22 | `07-00` Reservoir | `00-05` CC | 2 | 4 |
| `00-28` | Castle Corridor | 22,22 | `00-16` CC | `07-17` Reservoir | 3 | 7 |
| `01-13` | Chapel | 42,22 | `01-00` Chapel | `02-06` Study | 6 | 5 |
| `02-13` | Study | 39,27 | `10-01` Forbidden Area | `02-14` Study | 2 | 9 |
| `10-07` | Forbidden Area | 33,29 | `07-27` Reservoir | `10-00` Forbidden Area | 6 | 5 |
| `07-38` | Reservoir | 13,31 | `08-20` Arena | `07-04` Reservoir | 6 | 4 |

Shape:
- All 16 links are horizontal.
- 10 transition rooms belong to the sector on their left side and 6 to the sector on their right. Of the inter-sector records, 16 go from a T room to the other sector and 16 go into a T room from the other sector.
- None of the 32 neighbour rooms holds a boss door (special 0x02). Most hold a *wooden door* object (special 0x00) at the edge facing the transition room (VERIFIED, E4).
- The Chaotic Realm (sector 11) has no door link: it is entered by event.

**Cross-check.**
- Reports 10 and 11, and `feasibility-randomizer-core.md`: 343 rooms and 725 doors match exactly. The 16 links match randomizer-core's 16 and the transition list's 16 entries.
- Report 11 gives Fuse's area model as 34 door definitions = 17 links + the Chaotic link. The difference of 1 is Fuse's split of the Underground Cemetery (and Eastern Reservoir) out of DSVEdit sector 7: one of Fuse's area boundaries is an intra-sector door in ROM terms. I did not open Fuse's table to identify which door, because that material may not be copied. Reading the record list in `fuse-logic.md` would settle it.

### 1.2 Fusion (VERIFIED, E1)

| Measure | Value |
|---|---|
| Areas / rooms | 7 / 382 (87, 54, 61, 39, 48, 52, 41). Room-entry pointer table at **`0x0879B8BC`** (found here; next to the door pointer table `0x0879B894`). Entry stride 0x3C, confirmed by MD 0x083C2C4C + 87·0x3C = S1 0x083C40B0 |
| Room size | First two bytes of the clipdata and BG1 blobs are width and height in blocks. They agree for all 382 rooms, for example tube rooms 19x14 = 15x10 visible + 2-block margins |
| Door slots | 898 = 891 doors + 7 per-area terminators (type 0). 648 `HATCH_CAN_LOCK`, 144 `NO_HATCH`, 65 `OPEN_HATCH`, 34 `AREA_CONNECTION` |
| `LOAD_EVENT_BASED_ROOM` doors | **54** (MD 18, S2 13, S3 6, S5 14, S6 3). `sEventBasedConnections` has 60 entries over exactly 54 distinct (area, srcDoor) pairs. **The "33" in randomizer-core and gameplay-loops is wrong**: re-running that study's own `fusion_census.py` prints 18+13+6+14+3 = 54 |
| `sAreaConnections` (`0x083C8B90`) | 34 entries + 0xFF terminator, inside an array sized [36] (one spare slot, used by E3) |
| `sElevatorRoomPairs` (`0x083C8BFC`, 11 × 4 B) | 4 Main-Deck-internal elevators (rooms 60-61, 19-24, 43-24, 75-76), 6 MD to sector, and MD r67 to S1 r31 (Restricted Lab) |
| Exit offsets | `xExit` ±32 for hatches (357/356 doors) and ±16 for area connections and no-hatch doors. Units are such that arrival x = door block + offset (E3) |

The 17 area connections, as 34 records, classified by trigger shape and edge:

| Class | Links (src area/room/door ↔ dst) | Trigger | Rooms |
|---|---|---|---|
| **Sector tubes (MARS `sector_shortcuts`)** | S1/48/104 ↔ S2/52/127; S1/49/107 ↔ S3/38/86; S2/53/130 ↔ S4/44/108; S3/37/89 ↔ S5/37/83; S4/43/106 ↔ S6/36/81; S5/31/2 ↔ S6/37/84 | 1x2 blocks at the edge (y 7-8) | 12 identical 19x14 tube rooms, track 3. Each has the tube on one edge and a `HATCH_CAN_LOCK` (y 5-8) on the other |
| **Side link not in MARS** | S4/23/77 ↔ S5/50/123 | 1x2 (S4) and 1x4 (S5) | Large rooms 64x24 (track 9) and 49x24 (track 8), not buffer rooms |
| **One-block passages** | MD/55/127 ↔ S2/24/55; MD/68/156 ↔ S2/36/83; MD/62/143 ↔ S6/22/45 | 1x1 at a left/right edge | INFERRED: morph-ball-height crawlways (1-block trigger, and `NO_HATCH` 1-block partner doors in the same rooms). Clipdata not decoded |
| **Elevators** | MD/28/67 ↔ S1/41/0; MD/25/68 ↔ S2/29/0; MD/29/69 ↔ S3/20/0; MD/26/70 ↔ S4/27/0; MD/30/71 ↔ S5/25/0; MD/27/72 ↔ S6/17/0; MD/67/154 ↔ S1/31/65 (Restricted Lab) | 3x1, top/bottom | Elevator shafts, track 30 |

- All 34 records carry `DISPLAY_LOCATION_NAME`.
- None is the source or destination of an event-based connection (VERIFIED, E4).

**Cross-check.**
- Report 01: door counts 206/116/147/91/119/125/94 match, because the slots include the terminators.
- Report 01 and randomizer-core give 17 area connections and 34 records: these match.
- The review's facing analysis (7 vertical, 7 tube-shaped, 3 square) matches, but **the 3 "square" links are on left/right room edges, so they are horizontal**.
- MARS `connections.py` (VERIFIED, WebFetch) has 6 shortcut pairs:
  - `SHORTCUT_LEFT_DOORS = [0x6B, 0x7F, 0x59, 0x6C, 0x02, 0x51]`
  - `SHORTCUT_RIGHT_DOORS = [0x68, 0x82, 0x56, 0x6A, 0x53, 0x54]`

  That is exactly the 12 tube-room doors above. MARS elevator tops and bottoms cover the 7 elevator links plus 4 Main-Deck-internal ones.
- MARS therefore models 13 of the 17 links. AQA-ARC and the 3 one-block passages are outside its schema. `gameplay-loops.md`'s "6 tubes" is MARS's count; the ROM has 10 horizontal links.

---

## 2. Compatibility rules for pairing a Fusion connector with an Aria connector

### 2.1 What an arrival is, measured

| Engine | Arrival data | Measured behaviour |
|---|---|---|
| Aria (E2) | Room header, camera, player screen position | Entering through a door sets the camera to `(dest_x, dest_y + 48)` (3 of 3 doors). Player screen x is 4 when entering at a left edge and 236 at a right edge. **Screen y is carried over from the previous room** (111 in all three). MenuState 3 lasts 11-15 frames. On a sector change the native area banner appears ("Inner Quarters" on entering `04-03`, screenshot `e2-0403-arrival.png`) |
| Fusion (E3) | `gCurrentArea`, `gLastDoorUsed`, `gSamusDoorPositionOffset` | Arrival at door d: x = door x + exit, which put Samus at 224 qpx in S1/49. y = (yEnd+1)·64 − 1 − offset: 575 with offset 0. The music, minimap and "Sector 1 (SRX)" banner come from room and door data (`e3-s1-tube-arrival.png`) |

**Consequence.** A foreign arrival needs a small **arrival record per connector end**:
- Aria: `{room ptr, camera x/y, player x, player y, facing}`. Player y must be supplied, because Aria inherits it.
- Fusion: `{area, door, offset 0}`.

The generator computes these from the vanilla door that normally leads into that end. They are seed data, not room edits (INFERRED from E2 and E3).

### 2.2 Rules

| Property | Rule | Basis |
|---|---|---|
| Facing | Pair a walk-left exit with an end the player enters walking left. Aria: a T room's right door, or a neighbour's left door. Fusion: a left-edge connection door. Never turn the player around | E1 sides. DSVRandom and Fuse do the same (reports 03, 04) |
| Opening height | Irrelevant to the crossing itself, because each side arrives through its own vanilla opening. It matters only for the *character* (next row) | INFERRED from 2.1 |
| Arrival spawn, Samus | Standing 31 px, morph 15 px (samus-in-aria study). Aria transition rooms are full-height halls (screenshot `e2-0323-arrival.png`); Fusion tube rooms are her native tubes | VERIFIED pictures; fit INFERRED |
| Arrival spawn, Soma | Hurt box 12x28, top at −32 (soma-in-fusion review C2). Tube interior where Samus (31 px) stands should hold Soma. The terrain box is unknown (soma study S1). **One-block passages need slide or bat**; tag them `requires: tunnel_16` | Partly VERIFIED, rest INFERRED |
| Hatch versus doorway | Aria ends are open doorways. The neighbour's wooden-door object must be openable by Samus-in-Aria (not checked). Fusion tube ends have no hatch on the connection side; the inner hatch's lock level is a normal logic gate, not a crossing problem. **Promoted Fusion hatch doors:** the arrival hatch must be gray or within the current security level, otherwise the arriving player is boxed into one room | Decomp: the hatch opens if `lockType <= securityHatchLevel` (report 01). Lock types not decoded |
| Elevators | Pair only with elevators (Fusion-internal, MARS `elevator_connections`). A cross-game pairing would need an Aria up/down end. Aria has 65+65 up/down records but **no vertical boundary**, and an arrival falling into an Aria shaft generally cannot climb back without items, which fails `arrival_free`. Pairing them would also need the Samus elevator pose to survive a warm boot. **Unusable cross-game at first** | E1. Elevator-pose after warm boot ASSUMED hard |
| Event-variant rooms | Exclude the 54 `LOAD_EVENT_BASED_ROOM` doors and their target rooms. Exclude MD/67/154 ↔ S1/31/65 (the Restricted Lab detaches) | E1, report 01 |

### 2.3 Classification of the pool

| Class | Count | Pairing |
|---|---|---|
| Aria T-room link, either end | 16 links (32 ends); 14 excluding the two Forbidden Area links if the lead keeps them out | **Data only** |
| Fusion tube-room end | 12 ends (6 links) | **Data only** (+ sign tiles, below) |
| Fusion AQA-ARC side link | 2 ends | Data only, but it arrives into a big room, not a buffer (review for enemies) |
| Fusion one-block passages | 6 ends | Data only. Character-gated: morph / slide / bat |
| Fusion elevators | 14 ends | Fusion-internal only (unusable cross-game without new mechanics) |
| Promoted interior door pair (either game) | Fusion 257 and Aria 65 candidate non-bridge horizontal pairs | Data only (door type → area connection in Fusion, E3). Needs a lock-level and enemy review per pair |
| New tube or transition room | any | **Room edit**: a new room entry, a wall opening with hatch clipdata and BG1 in the host room, and minimap tiles. In Aria, a cloned 1x1 T header can reuse the graphics and only needs a door list, a map cell and a repoint of the 16-entry transition list |

**Cosmetic:** each tube room shows the two sector numbers on BG1 (screenshot: "3 ◄◄ ►► 1"). MARS rewrites them (`SHORTCUT_NUM_BLOCKS`, coordinates (6,3)/(9,3)). A cross-game link needs one new block ("castle" glyph) written the same way. This is a data write plus 1-2 new tiles.

### 2.4 The lead's example, end to end

**"Walk from Sector 1 through a side tube into the Dance Hall."**

Both Dance Hall boundaries put the Dance Hall on the **west** side of their transition room (`03-23`: DH `03-13` | IQ `04-03`; `00-07`: DH `03-14` | CC `00-08`, E1). So you always enter the Dance Hall walking **left**. Sector 1 has two tube rooms:
- 1/48 has its tube on the **right** (d104, vanilla to TRO).
- 1/49 has its tube on the **left** (d107, vanilla to PYR).

The facing-correct pairing is therefore **S1 west tube ↔ Dance Hall east transition room**.

| Step | Data |
|---|---|
| Player route | S1 interior → hatch 1/49/d105 (right edge of tube room 49) → walk left through tube room 49 → tube door **1/49/d107** (left edge, trigger x=2, y 7-8) → *crossing* → arrive at the right edge of **`03-23`** (Dance Hall transition room, 1x1, 0 enemies) → door `03-23` d0 → **`03-13` Dance Hall** (5x1, arrival camera (1040, 48), E2) |
| Fusion write | `sAreaConnections` entry (1, 107, 0x80 + link#). The S1 tube door keeps type 0x51 |
| Aria write | Side-table entry: door record of `03-23` d1 (screen (1,0), vanilla destination `04-03`) → link#. Vanilla bytes stay |
| Arrival into Aria | Room `0x08514D70`, camera (0, 48) (the record `04-03` d1 has destination (0,0)), player x 236, y 111, facing left: E2's measured arrival "via `04-03` d1" |
| Arrival into Fusion (way back) | Area 1, `gLastDoorUsed` = 107, offset 0. Samus at 224 qpx, y 575 in room 49 with the SRX banner: E3's measured arrival |
| Orphaned ends (coupled pairing) | PYR tube **3/38/d86** (walk right) and IQ **`04-03` d1** (walk left, 1x2 room, lower screen). Facing-compatible, so the generator pairs them as a second cross-game link, "PYR tube ↔ Inner Quarters", also data only. IQ is entered bare (no buffer room; 3 enemies in `04-03`) |
| Music | Arrival plays Aria sector 3's song 5 (Dance Hall) or Fusion room track 3 (tube). Both come from the engines' tables |
| Banner | Fusion: native "Sector 1 (SRX)" (VERIFIED E3). Aria: native "Dance Hall" on entering sector 3. **After a warm boot, whether the banner fires is not checked** (spike S5) |
| Logic | Both sides are walk-through. `arrival_free` holds for any character that can walk. The S1 hatch d105 lock level gates the onward route only |
| Character | Samus: native in S1 and an S2 port in the castle. Soma: native in the castle and an S3 port on the station; the tube is 2 blocks tall at the trigger, which Soma fits standing (INFERRED) |

**Verdict: a data-only pairing on both sides.** It needs the generic engine pieces of section 4 (the exit hook, the arrival entry and the warm-boot kernel) but no edit to either room. The east tube (1/48/d104) could also lead to the Dance Hall, but only by turning the player around at arrival. I recommend against that.

---

## 3. How many more connectors, where, and at what cost

**Supply (horizontal ends, by facing).** Aria has 16 walk-left and 16 walk-right ends (14 + 14 without the Forbidden Area). Fusion per area:

| Fusion area | Tube ends | Other horizontal ends | Total | Under-supplied? |
|---|---|---|---|---|
| Main Deck (86 rooms, the hub) | 0 | 3 one-block | 3 | **Yes**: no walkable horizontal end |
| S1 SRX | 2 | 0 | 2 | Yes |
| S2 TRO | 2 | 2 one-block | 4 | Marginal |
| S3 PYR | 2 | 0 | 2 | Yes |
| S4 AQA | 2 | 1 (AQA-ARC) | 3 | Marginal |
| S5 ARC | 2 | 1 (AQA-ARC) | 3 | Marginal |
| S6 NOC | 2 | 1 one-block | 3 | Marginal |

**Maximum cross-game links:**
- min(Aria walk-right exits, Fusion walk-left exits) + the converse = 10 + 10 = **20** with every Fusion horizontal end crossing.
- **14** with tube-class ends only.

Either way, some Aria links must stay Aria-Aria, because Aria supplies 28-32 ends to Fusion's 14-20. A "well-shaped" mixed graph has the following properties (INFERRED design target):
- every Fusion area touches the castle at least twice;
- the Main Deck touches it at least twice by walkable ends;
- each Fusion area keeps at least one internal horizontal link or elevator so it is not a pure corridor.

That needs about **10-12 more Fusion ends (5-6 pairs)**: MD +4, S1 +2, S3 +2, S4/S5/S6 +2 between them.

**Where, and the cost:**

| Option | Cost | Use |
|---|---|---|
| **A. Promote an interior Fusion door pair** that is not a bridge (E4: MD 68, S1 24, S2 49, S3 25, S4 32, S5 41, S6 18 candidates). Each pair gives one walk-left and one walk-right end | **Data only**: door type low nibble → 1, plus an `sAreaConnections` entry (E3). Per pair: about 0.5 day of curation (lock level, enemies, scroll, save distance) | **Recommended default.** Prefer pairs next to Navigation or save rooms and gray hatches |
| B. Promote an Aria interior pair (65 non-bridge pairs: Chapel 9, DH 8, FG 16, UR 18, Arena 4, TF 10) | Data only (side-table entry) | Only if a seed wants more castle ends. Not needed for balance |
| C. Clone a tube room into a sector, attached through a new hatch in an outer wall | Room edit: 1 host room (clipdata + BG1 wall opening, hatch), 1 new room entry reusing tube graphics, 2 door entries (the per-area door table must be repointed; it is terminated by type 0), and minimap tiles. INFERRED 2-4 days each with MAGE-class tooling, plus a test | Fallback if promoted pairs feel wrong in play-tests |
| D. Clone an Aria transition room | A new 36-byte header reusing layers, a 2-entry door list, a map cell, and a repoint of the 16-entry list (`0x080017DC`, `0x080017FC`). INFERRED 1 day | Gives a buffer to the bare side of a split Aria link (for example IQ `04-03`) |

---

## 4. What each engine must do at a boundary that it does not do today

| Need | Aria | Fusion |
|---|---|---|
| Exit entry meaning "leave this game" | **Side table keyed by door-record address** (binary search over ≤ 64 entries), checked when MenuState 0x02000064 becomes 3 (door path `FUN_08010350`; `CheckShouldEnterDoor` 0x08011A44 is DSV-INFERRED). The vanilla destination stays as the fallback. Rejected: a sentinel destination pointer, because vanilla code may dereference it before the hook | **`sAreaConnections` destination area ≥ 0x80** = foreign link index. Hook right after `ConnectionCheckAreaConnection` sets `gCurrentArea`. Promoted hatch doors are retyped to area connections (MARS's `connect_doors` already does this for cross-area pairs). Must append into the table MARS repoints (pointer at `0x0806945C`, 8 extra slots) |
| Arrival through a door, for either character | Boot hook enters through TeleportPlayer fields (`0x020003F8` room, `0x020003FC` camera, `0x02000400` screen x/y, MenuState 8) with the per-end arrival record (2.1). Character-neutral, because Samus-in-Aria lives in slot 0 | Set area, `gLastDoorUsed`, offset 0, and enter room load (MARS start-location hook `0x08064E38` is the precedent). Character-neutral, because Soma drives `gSamusData` |
| Camera and scroll | From the arrival record: camera = destination + (0, 48) (E2) | Native, from the Samus position and scroll rectangles |
| Music | Native per-sector table `0x084F106C`. Each crossing restarts it, because the driver is reinitialised | Native room `musicTrack` (tube 3, elevator 30). Same restart. Optional: the generator may pick a "tube" track on both sides for continuity |
| Area banner | Native on sector change (E2). After a warm boot: set the "previous sector" to an invalid value so the banner fires (address not found; S5) | Native through `DISPLAY_LOCATION_NAME` on the arrival door (E3). Set flag 0x40 on promoted doors |
| Fade | Normal door transition (11-15 frames measured), then black-hold during the kernel switch | Area-connection fade (`ColorFadingStart(6)`) |
| Minimap and map screen | The T-room cell marks the link. Optional recolour (new map-tile colour index, map code edit). The map-tile metadata at `0x08116650` is regenerable (DSVEdit) | Tube rooms already have map tiles. A link marker means a minimap tile edit per connector room |
| Save and checkpoint | Per combined-rom §5: every crossing writes the **live** copies (about 6 KiB of byte writes, under 10 ms INFERRED); save rooms commit. Saves are 2-8 room hops from each T room (E4, Aria only). Add save points where hops > 4 (`04-15` 8, `00-29` 7) if the lead wants "save within 2 rooms" | Same. Fusion save-station distance not measured (save pads are sprites in spritesets, not parsed) |
| Enemy strength when late borders early | Enemy DNA is global per enemy type (`0x080E9644`). Scaling needs a hook at `Load_Entity` 0x0800F1FC | Sprite stats are global per sprite id. Scaling needs a hook at sprite init |
| Recommended first step | **Generator-side tier matching**: tag every connector end with its area's vanilla depth tier and pair within ±1 tier by default. Spawn-time scaling (gameplay-loops 15) comes later | same |

---

## 5. One world map

**Keep both native maps unchanged in scale and style:**
- Aria: 3008-cell castle map.
- Fusion: per-area minimap and pause map.

They cannot be merged meaningfully. Aria's map cell is a 256x256 room screen, Fusion's is one 15x10-block screen, and the coordinate systems are per game or per area.

**Add one shared "world graph" page:**
- **Nodes:** 11 Aria sectors (Chaotic Realm only as a goal node) and 7 Fusion areas. Optionally split the Cemetery for 19-20 nodes.
- **Edges:** the seed's links, each labelled with its two ends ("SRX west tube ↔ Dance Hall").
- **Visibility:** links are discovered on first pass. One bit per link in the shared block; at most 64 links means 8 bytes.

**Implementation in each engine (INFERRED):**
- **Per-seed data in ROM:** a 32x20 4bpp tilemap laid out by the generator, node label strings, an edge table (link id → tile cells to light), and a current-node lookup (area/sector → node id).
- **Shared tiles:** one tileset (about 40 tiles) used by both engines, so the page looks the same in both worlds.
- **Aria:** a new page in the pause map screen (MenuState 6), toggled with L/R or Select. It draws BG2 from the per-seed tilemap and masks undiscovered edges.
- **Fusion:** a new page reached from the pause map, with the same drawing. Fusion's pause map code is C in the decomp, so a page hook is well-defined.
- **Fade banner (optional, gameplay-loops):** a one-line "A → B" text drawn by the kernel during the black hold. It reuses the edge label strings.

---

## 6. Interaction with each game's own randomization, and softlocks

| Topic | Rule |
|---|---|
| Ownership | The generator alone writes every connector record. MARS `sector_shortcuts` and `elevator_connections` touch the same 12 tube doors, the elevator doors and the tube sign blocks. Either pass MARS vanilla values and overwrite afterwards (our pass runs after MARS and reads MARS's repointed table), or feed MARS the generator's own Fusion-internal elevator and tube pairs. Aria AreaRandom-style shuffles (our own, not Fuse's) run over the T links left in the `own` group |
| Groups | `boundary` (may cross): the T links, tube links, AQA-ARC and promoted pairs. `own`: elevators and links the generator keeps internal. `none`: excluded doors (row below) |
| Excluded | The 54 event-variant doors and the rooms they target. The Restricted Lab elevator MD/67/154 ↔ S1/31/65. Rooms named in `sNavigationRoomHatchLockEvents` / `sHatchLockEvents` (not resolved per room here). The Forbidden Area links `02-13` and `10-07` (lead decision). The Chaotic Realm (no door link) |
| One-way rooms | Buffer rooms are walk-through both ways, so a crossing never creates a one-way. Promoted pairs need a check that the arrival room can be left through the arrival door with no items (Fusion: hatch lock ≤ the starting level; Aria: no drop-only edges). Doing this needs clipdata or collision review per candidate |
| Event-locked rooms | No vanilla area-connection door is an event-based source or target (E4). The tubes may still be blocked by vanilla events or obstacles that MARS's base patch removes (ASSUMED; not checked) |
| Points of no return | Fusion's orbit-change entries (MD doors 0x0F, 0x0D, 0x86, 0x08 → escape rooms) and the Restricted Lab. Aria's Graham → Chaotic Realm chain. **Crossings disabled while an escape timer runs** (kernel refuses the exit and plays the native "locked" behaviour) |
| Softlock net | The never-logical warp-to-start in both games (MARS `start-warp`, an Aria equivalent) crosses engines if needed (randomizer-core §3.5) |

---

## Experiments run

| # | What | Command or script | Result |
|---|---|---|---|
| E1 | Connector inventory from both ROMs | `python3 -I tools/spikes/world-interleave/connectors.py "<aria.gba>" "<fusion.gba>" build/world-interleave` | Aria: 343 rooms, 725 doors, 16 T rooms = 16 links (32 records), all horizontal. Fusion: 382 rooms, 898 slots, 34 area-connection records = 17 links (6 MARS tubes, 1 AQA-ARC, 3 one-block, 7 elevators). Fusion room table found at `0x0879B8BC`. 54 event-variant doors. JSON written |
| E2 | Aria half of the example (vanilla): teleport into `03-23`, walk right to `04-03`, back left to `03-23`, then left into `03-13` | `python3 -I tools/spikes/world-interleave/aria_dance_hall_arrival.py` (needs `build/soma-in-fusion/aria-control.state`) | All three doors triggered. MenuState 3 lasted 15, 11 and 15 frames. Camera = destination + (0,48) on all three. Player x 4 or 236 at left or right entry, y kept at 111. "Inner Quarters" banner on entering IQ. `build/world-interleave/e2-*.json/png` |
| E3 | Fusion half (data-only redirect): Docking Bay door MD/0/d1 retyped to 0x51 with dstDoor 107, plus `sAreaConnections` entry (0,1,1) in the spare slot. Walk left | `python3 -I tools/spikes/world-interleave/fusion_tube_arrival.py` (builds `build/world-interleave/fusion-e3.gba`, loads `build/soma-in-fusion/fusion-try.state`) | Samus arrived in **S1 room 49 at door 107** (area 1, `gLastDoorUsed` 107, x 224, y 575 qpx), standing, with the "Sector 1 (SRX)" banner and the tube sign "3 ◄◄ ►► 1". No code. `e3-*.json/png` |
| E4 | Graph analysis (no ROM access): save/warp hop distances from T rooms, neighbour objects, non-bridge horizontal pairs per area, event connections touching connector rooms | `python3 -I tools/spikes/world-interleave/graph_analysis.py build/world-interleave` | Save hops 2-8, warp hops 3-11. No boss doors next to T rooms. Non-bridge horizontal pairs: Fusion 257, Aria 65 (CC, Study, IQ, CT and Forbidden are trees: 0). Event connections touching connector rooms: 0. `graph_analysis.json` |
| E5 | Re-ran randomizer-core's `fusion_census.py` | `python3 -I tools/spikes/randomizer-core/fusion_census.py "<fusion.gba>"` | Prints `LOAD_EVENT_BASED_ROOM` 18+13+6+14+3 = 54, so the "33" in that study and in gameplay-loops is a transcription error |

All runs stayed under 10 s each and ran one at a time.

## Alternatives considered

| Alternative | Why not (or not yet) |
|---|---|
| Sentinel destination pointer in Aria door records (for example a stub room header) | Vanilla code reads the destination header during the transition. A stub must be a fully valid room, or the hook must run before any read, and that ordering is unverified. The side table keeps vanilla bytes and has a safe fallback |
| Dedicated "portal rooms" built for crossings | Both games already have buffer rooms at every boundary (16 + 12). New rooms cost room edits for no gain |
| Cross-game elevators (Fusion elevator ↔ Aria vertical door) | Aria has no vertical boundary. Arrival into a shaft fails `arrival_free` without items. The elevator pose after a warm boot is unproven. Revisit after S1 |
| "6-10 added side hatches" (gameplay-loops) | Promoting non-bridge door pairs gives the same ends as data only (E3 shows retyping works). Hatches built by room edit are the fallback |
| Turn-around pairings (S1 east tube into the Dance Hall) | Possible by data, but the player exits walking right and arrives walking left. All precedents (DSVRandom, Fuse AreaRandom) match facing |
| Merging both native maps into one map screen | Different cell scales and coordinate spaces, and two map renderers. A shared abstract graph page is cheaper and readable in both engines |
| Decoupled (one-way) links by default | Harder to learn and needs a stronger `arrival_free` proof. Keep as an expert option (randomizer-core) |
| Fuse's 17-link Aria area model | Unlicensed data. The ROM-derived 16 links are exact and reproducible |

## Spikes, in order (riskiest first; the first is the lead's example)

| # | Name | Goal | Success criterion | Effort |
|---|---|---|---|---|
| 1 | **SRX west tube ↔ Dance Hall, end to end** | In a combined ROM (or the combined-rom kernel stub): Fusion exit hook on `sAreaConnections` area ≥ 0x80, warm boot, Aria arrival into `03-23` from the E2 record, Aria exit hook on the `03-23` d1 side table, warm boot, Fusion arrival at 1/49/d107 | Native Samus walks S1 → `03-13` → back to S1 with ≤ 1.0 s black, no logo, title or prompt, correct music both ways, and the room and position equal to E2/E3. Repeat 20 times with no divergence | 1-2 weeks after the kernel exists |
| 2 | Banner and state after a warm boot | Make Aria's area banner and Fusion's location banner fire on a cross-game arrival. Find Aria's "previous sector" variable | Both banners show on arrival, on the first try | 2-3 days |
| 3 | Promoted Fusion hatch pair, from a cold room load | Retype a `HATCH_CAN_LOCK` pair to area connection. Check the hatch graphics, collision and lock behaviour when the room is loaded fresh (E3 started with the room already loaded). Decode clipdata hatch lock types for all 891 doors | Hatch opens and closes correctly; lock-level table emitted to JSON | 3-5 days |
| 4 | Foreign-character arrival | Soma (S3 proxy) arrives in 1/49 and passes the tube; Samus (S2 port) arrives in `03-23` and opens the `03-13` wooden door | Both reach the next room with no items | depends on the character ports |
| 5 | Connector JSON → generator | Feed `aria_connectors.json` / `fusion_connectors.json` (plus curated promoted pairs and tiers) into the boundary group. Facing match, coupled pairing, `arrival_free`, tier matching | 1000 seeds: every link facing-correct, every Fusion area ≥ 2 cross links, no tier gap > 1 | 1 week |
| 6 | World-graph page | Draw the per-seed graph page in Aria's pause map, then in Fusion's | Same picture in both engines; discovered bits read from the shared block | 2-3 weeks |
| 7 | Tube sign glyph and map markers | A castle glyph in tube rooms (MARS-style block writes); a T-room marker on the Aria map; a minimap marker on Fusion | Visible on all seed connectors | 3-5 days |
| 8 | Elevator cross-game (optional) | Prove or refute a Samus elevator arrival after a warm boot | Decide whether elevators ever join `boundary` | 1 week |

## Decisions needed from the lead

| Question | Options | Recommendation |
|---|---|---|
| The lead's example uses which Sector 1 tube? | (a) West tube 1/49 → Dance Hall via `03-23` (facing-correct); (b) East tube 1/48, with a turn-around arrival | (a) |
| How to add Fusion boundary ends | (a) Promote about 6 interior door pairs (data only); (b) build 6-10 new tube rooms or hatches (room edits); (c) no additions (10-14 cross links) | (a), then (b) only if play-tests ask for it |
| Are the 3 one-block Main Deck passages in the pool? | (a) Yes, character-gated in logic; (b) no | (a) for Samus-capable seeds |
| Forbidden Area links (`02-13`, `10-07`) | in or out | Out at first, as randomizer-core recommends; revisit after review |
| Elevators | Fusion-internal (MARS shuffle) or cross-game later | Fusion-internal |
| Late area next to early area | (a) generator tier matching only; (b) plus spawn-time scaling | (a) at S1, (b) later |
| Banner on crossing | native banners only, or an extra "A → B" line during the black hold | Native first; the line as polish |

## Not checked

- Fusion hatch lock levels (clipdata hatch blocks) for any door, including the S1 tube room hatch d105 and the arrival hatches of promoted pairs.
- Whether vanilla Fusion blocks any tube by event or obstacle before MARS's base patch.
- What the 3 one-block passages are physically (clipdata not decoded), and enemies or sprites in any Fusion connector room (spritesets not parsed). Fusion save-station distances.
- Aria: the address of the "previous sector" used by the banner; whether `CheckShouldEnterDoor` 0x08011A44 is the right exit hook point (it is DSV-INFERRED); whether Samus-in-Aria can open wooden-door objects (special 0x00) next to every T room.
- Whether a cross-game arrival into Aria needs the y position inherited from the previous room exactly. I measured y = 111 for three doors on one floor height only.
- Fusion arrival timing: E3 sampled every 10 frames, so area-connection fade length is about 15 frames, not exact. Combined black time with the warm boot is still INFERRED (0.4-0.9 s, combined-rom study).
- Which Aria door Fuse treats as the 17th area link (Cemetery split). Fuse data was not opened.
- Soma's terrain collision box in tubes and one-block passages (soma study S1).
- Whether MARS's `set_elevator_connections` repoint at `0x0806945C` leaves room for our foreign entries in every MARS version.
