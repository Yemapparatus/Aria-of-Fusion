# What each world asks of a visiting hero (hero gates)

Status: one-hour push, 2026-11-11. Research only: two scripts over the vanilla ROMs, nothing built into any image.
Independently verified the same day (section 7): both scripts re-run with identical output; six ends tried in the
emulator; **the Aria per-end labels were on the wrong side and are corrected below**. The logic side of both hero ports (directive of 2026-11-11: Samus playable in Aria, Soma playable in
Fusion; crossings at sector and area boundaries).

Scripts (spike, `tools/spikes/hero-gates/`), each about 1 to 11 s, output in `build/hero-gates/`:

| Script | Reads | Writes |
|---|---|---|
| `fusion_gates.py` (about 65 s with the door table) | Fusion room entries, clipdata (RLE), door table, area connections; clip value names parsed at run time from `ref/mf` headers | `fusion_gates.json`: per-sector block and room counts per gate kind, the 34 boundary ends with a reachability walk per kit, in the end's room and one room further |
| `aria_gates.py` | Aria room headers, entity lists, collision layer (read as `tools/spikes/samus-in-aria/collision_census.py` does), the 32 ends from `tools/aria_bounds.py` | `aria_gates.json`: per-area object and water counts, the 32 ends with a walk per kit for Samus and for Soma in the room behind each end |

Both print numbers and names only; no ROM bytes. **The walk is a coarse grid model** (stated in each script's
`MODEL` comment): it says which abilities a room asks for, not whether a route is frame-exact. Where it can be
checked against an in-game result it agrees in part (section 3.1).

## 1. Aria for Samus: what the castle gates by Soma's abilities

| Castle gate (Soma) | Count from the data | Samus passes it with | Tag |
|---|---|---|---|
| High ledges and shafts (Malphas double jump 87 px, Hippogryph about 225 px, Giant Bat flight) | 1 of 32 boundary ends needs more than a plain jump within one room (03-23 right, the side of the shipping arrival dance-hall-03-23: the hero walks left into Dance Hall 03-13: Hi-Jump for Samus, Hippogryph for Soma) | Plain jump 70.75 px is about Soma's; Malphas-height ledges need Hi-Jump (104 px) or a wall jump; Hippogryph and bat shafts need Space Jump | count VERIFIED by the walk; equivalences INFERRED from the measured heights (feasibility-soma-in-fusion 4) |
| Slide gaps (16 px) | 4 of 32 ends need a 16 px crawl in the room the hero walks into (03-23 left into 04-03, 00-34 left into 04-16, 00-07 right into 03-14, 00-27 left into 05-01; sides corrected, section 7). Castle-wide: 16 px gaps over 4.5 % of floor cells (samus-in-aria census 4.2) | Morph Ball | VERIFIED walk; reading every 16 px gap as a slide gap INFERRED |
| Back-dash (Grave Keeper) | Not a terrain gate in the data read here | Nothing needed | ASSUMED |
| Bat and Giant Bat (flight) | Not separable from "unlimited climb" in the walk; Chaotic Realm rooms not walked | Space Jump | INFERRED |
| Underwater walking (Skula) and the water surface (Undine) | Water in 203 of 343 rooms; 25,432 water cells, 15,577 of them in the Underground Reservoir (40 of its 56 rooms). Forbidden Area and Chaotic Realm are mostly water by room count | Fusion underwater physics: Gravity Suit for free movement; Undine's surface walk has no Samus equivalent except Gravity plus jumping, or Space Jump over the surface | counts VERIFIED (collision bit 3); mapping INFERRED (report 08 maps both to Gravity) |
| Breakable walls | 18 objects of subtype 0x08/0x09 over the 12 areas (1-3 per area, none in Chaotic Realm). They are entities, not collision: the walk ignores them | An entity proxy that takes Samus's beam or missile (samus-in-aria 3.7). Which walls need a specific Soma weapon was not read | count VERIFIED; weapon need not checked |
| Switches and candles hit by a weapon | 359 candles; switch objects not identified (special subtypes other than 0x00, 0x02, 0x08/0x09, 0x1C, 0x1F are unnamed here: 0x07, 0x0E and 0x0F are the most common) | Beam hits must reach candle and switch objects (the same proxy) | VERIFIED counts, names ASSUMED unknown |
| Boss doors (0x02) | 32 boss-door objects; 10 bosses in rooms with doors (aos-kb 6.1) | Samus must be able to beat the boss; the door opens on the boss flag | VERIFIED count |
| Soul-gated places (Chronomage time stop, Galamoth) | Not identified in the data here | Item or flag gates (samus-in-aria study, table at its line 347) | ASSUMED |
| True ending: three souls | Flame Demon, Giant Bat and Death equipped before Graham (game knowledge, not read from the ROM) | The seed must give Samus an equivalent trigger: three items, or the flag set by another rule. A Samus-only run cannot equip souls | ASSUMED; needs a decision |

What the walk says per Aria end (`aria_gates.json`): **26 of 32 ends lead on with nothing**, 4 need a 16 px crawl,
1 needs Hi-Jump or Hippogryph, and 1 (02-13 left, walking right into Study 02-14; side corrected, section 7) reached no door for any kit: not explained,
probably a room the model misreads (vertical doors or a one-way floor). Not checked in the emulator.

Limits: Soma and Samus are modelled with the same body (4 cells standing, 2 crawling); only jump heights differ.
Soma's plain jump is modelled as 8 cells (64 px, ASSUMED); port-terrain-fit.md models him at 6 cells, so the Soma
column here is generous. One
room deep only. Objects (walls, moving platforms, wooden doors) are not walls in the model.

## 2. Fusion for Soma: what the station gates by Samus's abilities

Counts from the clipdata of every room, `rooms/blocks` per sector (`fusion_gates.json`, VERIFIED by the script; the
kinds are the decomp's clip names). "Tunnels" are runs of 2 or more non-solid blocks with a solid or breakable block
directly above and below: one-block passages by shape (INFERRED, not every one is a real route).

| Gate | MD | S1 | S2 | S3 | S4 | S5 | S6 | Rooms | Soma passes it with |
|---|---|---|---|---|---|---|---|---|---|
| Morph tunnels | 24/43 | 16/21 | 21/33 | 10/16 | 19/36 | 13/16 | 12/17 | 115 | Slide (12 px hurt box) if his terrain box fits 16 px (S1 of the soma study, not measured), else Giant Bat |
| Bomb blocks | 3/3 | 1/4 | 12/35 | 7/26 | 6/29 | 6/13 | 6/12 | 41 | A weapon or soul that counts as a bomb (design); no Aria equivalent |
| Bomb chains | 1/21 | 2/16 | 4/48 | 1/6 | 5/82 | 5/87 | 4/67 | 22 | As bombs |
| Missile blocks | 1/1 | 3/7 | 1/1 | 0 | 4/13 | 2/2 | 0 | 11 | A red soul mapped to missile damage |
| Power-bomb blocks | 3/12 | 0 | 2/3 | 3/5 | 2/5 | 7/44 | 3/58 | 20 | A red or yellow soul mapped to power bomb |
| Screw Attack blocks | 4/50 | 9/115 | 4/33 | 5/50 | 2/12 | 2/24 | 7/100 | 33 | Nothing natural; a dash or rush soul flagged as screw (design) |
| Speed-booster blocks | 6/39 | 2/8 | 1/6 | 7/73 | 7/37 | 6/68 | 5/150 | 34 | Black Panther run flagged as speed (design); shinespark shafts need bat or Hippogryph |
| Shot blocks | 11 | 8 | 17 | 9 | 11 | 15 | 10 | 81 | Any weapon hit (S4 of the soma study) |
| Crumble blocks | 11 | 2 | 12 | 11 | 5 | 12 | 8 | 61 | Walk over them: nothing |
| Ladders (wall or ceiling rungs) | 8 | 12 | 2 | 8 | 12 | 8 | 7 | 57 | Room edits or bat (soma study: "ladder rooms edited") |
| Water (room effect) | 0 | 5 | 2 | 0 | 21 | 7 | 2 | 37 | Skula (move underwater), Undine (surface) |
| Lava, acid, heat | 0 | lava 2, acid 4 | 0 | lava and heat 8 | 0 | 0 | 0 | 14 | A resist soul or hazard-off for Soma (design) |
| Cold | 1 | 0 | 0 | 0 | 0 | 12 | 0 | 13 | As heat |
| Hatches by colour (blocks/4 about hatches) | blue 16, green 68, red 96, gray 40 | blue 8, green 16, gray 8 | blue 28, gray 8 | green 52, gray 8 | blue 8, red 48, gray 8 | yellow 88, gray 8 | green 16, red 16, gray 8 | | Security levels are data (events), not abilities: any hero opens an unlocked hatch by hitting it. Soma's weapon must count as a beam hit |
| Elevators | 15 | 2 | 1 | 1 | 1 | 1 | 1 | | Delegated to Samus's pose code (soma study) |

One clip value outside the decomp's enum (143) occurs once; it is counted as solid.

## 3. The boundaries: what a hero arriving with nothing needs to walk on

### 3.1 Fusion, 34 ends (`fusion_gates.json`, field `ends`)

Kits tried, cumulative: none, Morph, Bombs, Missiles, Hi-Jump, Speed, Screw, Power Bombs, all (Space Jump). For
each end the walk starts at the end's door, in the end's room and then in each room behind its other doors.

| Ends | Count | First room | Room behind | Needs (Samus terms) |
|---|---|---|---|---|
| Main Deck elevator lobbies to S1-S6 (d67-d72) | 6 | the lobby room | elevator rooms | nothing; hatches blue L1 and green L2 on the lobby walls |
| Sector-side elevator rooms (d0 in S1-S6) and MD d154 / S1 d65 | 8 | the shaft: the walk cannot leave it | room 2 of each sector; MD 66; S1 30 | the elevator ride itself (delegated). The script's own output walks room 2 of every sector and MD 66 out **with nothing** (hatches are air in the model); S1 30 (behind the lab elevator, S1 d65) needs Bombs. Emulator, S1 (section 7): a fresh Samus rides in and walks on through 1/2 to 1/1 and 1/11. (Corrected: this row said "event-opened gray hatch; not walked".) |
| One-block passages MD-S2 (2 pairs) and MD-S6 (1 pair) | 6 | morph tunnel | MD rooms 49, 59: Morph; S2 rooms 56, 60: Bombs (bomb chain); MD 64: nothing; S6 20: Space Jump by the walk | Morph Ball by the model at every passage end. **But the arrival is in ball pose**, which the model ignores: m2-boundaries-fusion.md 4 measured a fresh Samus rolling 0/68 to 0/59 to 0/58 and 2/36 to 2/60 with no items. In the arrival direction the tunnel itself asks nothing; Morph is needed only to come back or to re-enter a tunnel after unmorphing (INFERRED). |
| Sector-to-sector tubes | 14 | the tube room: walk-through | see below | **Screw Attack at 9 of 14 tube ends** |

Tube ends in detail (room behind the tube, first kit that leaves it, abilities without which no exit is reached):

| End | Room behind | First kit out | Needed |
|---|---|---|---|
| S1 d104 (to S2) | S1 39 | Screw | Morph, Screw |
| S1 d107 (to S3) | S1 20, lava | Screw | Morph, Screw |
| S2 d127 (to S1) | S2 33 | Screw | Screw |
| S2 d130 (to S4) | S2 5 | Screw | Screw |
| S3 d86 (to S1) | S3 9, heat | Screw | Screw |
| S3 d89 (to S5) | S3 28 | Screw | Bombs, Screw |
| S4 d77 (to S5) | S4 21 and 14, water | none / Bombs / Morph | nothing for one exit by the model; disputed: in the emulator a fresh Samus did not leave the tube room 4/23 in 600 frames (m2-boundaries-fusion.md 4) and port-terrain-fit.md cannot resolve it |
| S4 d106 (to S6) | S4 45 | Morph | Morph |
| S4 d108 (to S2) | S4 35, water | all | Screw, Space Jump |
| S5 d123 (to S4) | the tube room itself, water | Speed | Speed Booster |
| S5 d2 (to S6) | S5 30 | Screw | Screw |
| S5 d83 (to S3) | S5 36 | none | nothing |
| S6 d81 (to S4) | S6 0 | Screw | Bombs, Screw |
| S6 d84 (to S5) | S6 5 | Screw | Screw |

Check against the one measured case: m1-mars-base.md 19.3 found by tracer runs that S1 room 20 needs Screw Attack,
Morph Ball and Space Jump. The walk gives Morph and Screw and misses Space Jump (the model's ball and jump rules are
generous). So the walk's "needed" lists are a **lower bound**. INFERRED.

### 3.2 Aria, 32 ends (`aria_gates.json`)

Sides corrected by the verifier (section 7): an arrival at `bound-R-left` replaces R's left neighbour with the other
world, so the hero walks right, into R's right neighbour. The script labels each result with the side of the room it
walks; the hero who meets that room arrives at the opposite end. The ends below are the arrival ends.

| Result in the room the arriving hero walks into | Ends |
|---|---|
| Walk on with nothing | 26 |
| Needs a 16 px crawl (Samus Morph, Soma slide) | 03-23 left (Inner Quarters 04-03), 00-34 left (04-16), 00-07 right (Dance Hall 03-14), 00-27 left (Floating Garden 05-01) |
| Needs Hi-Jump (Samus) or Hippogryph (Soma) | 03-23 right (Dance Hall 03-13; the shipping arrival dance-hall-03-23 is this side) |
| No exit found by the model | 02-13 left (Study 02-14): unexplained |

Breakable walls stand in the rooms entered from 09-24 right (Top Floor 09-18) and 03-23 right (Dance Hall 03-13);
the walk does not see them.

## 4. A table the seed logic can start from

Requirements are in a hero-neutral vocabulary: the seed maps each to items per hero. "Either" means Samus's or Soma's
item satisfies it.

| Requirement | Samus satisfies with | Soma satisfies with | Basis |
|---|---|---|---|
| `crawl16` | Morph Ball | slide (if S1 confirms 16 px) or Giant Bat | both studies |
| `ledge5` (about 5 blocks) | Hi-Jump, wall jump, Space Jump | Malphas, Hippogryph, Giant Bat | measured heights |
| `shaft` (unbounded climb) | Space Jump | Hippogryph (one boost per airtime, partly), Giant Bat | measured |
| `bomb_block`, `bomb_chain` | Bombs | a soul flagged as bomb (to be chosen) | clip kinds |
| `missile_block` | Missiles | a red soul flagged as missile | clip kinds |
| `pbomb_block` | Power Bombs | a soul flagged as power bomb: Mandragora or Bomber Armor (the lead, 2026-11-17 and 2026-11-19; `m8-soma-souls.md` 7.10) | clip kinds |
| `screw_block` | Screw Attack | a soul flagged as screw (rush or dash) | clip kinds |
| `speed_block` | Speed Booster | Black Panther flagged as speed | clip kinds |
| `wave_gate` (2026-11-19) | Wave Beam | one of the twelve souls of his logical Wave Beam: Altair, Arachne, Axe Armor, Beam Skeleton, Demon Lord, Legion, Lightning Doll, Nightmare, Siren, Tiny Devil, Valkyrie, Creaking Skull (the lead, b380b82; a listed soul once built, Reading) | the gate's switch side, `m8-soma-souls.md` 7.4 |
| `speed_block_below` (2026-11-19) | Speed Booster (a vertical shinespark) | Hippogryph (the lead's decision; Black Panther only for `speed_block`, the horizontal ones) | clip kinds and a block-grid model, `m8-soma-pickups.md` 26 |
| `water` | Gravity Suit | Skula (inside), Undine (surface) | report 08 |
| `heat`, `lava`, `acid`, `cold` | Varia, Gravity | a resist soul (to be chosen) | room effects |
| `security_L1`-`L4` | the level's event | the same event | data, hero-neutral |
| `break_wall` (Aria objects) | beam or missile via proxy | any weapon | samus-in-aria 3.7 |
| `boss_flag` | beating the boss | beating the boss | aos-kb 6.1 |
| `true_ending` | three items standing for the three souls (decision) | Flame Demon, Giant Bat, Death | ASSUMED |

Per-end requirements: Fusion ends as in 3.1 (passage ends `crawl16`, plus `bomb_chain` behind S2's; the nine
Screw tube ends `screw_block`, three of them also `crawl16` or `bomb_block`; S5 d123 `speed_block`; S4 d108
`screw_block` + `shaft`; elevators: the ride plus an event hatch). Aria ends as in 3.2.

## 5. The five gates that most shrink the world for each visiting hero

Ranked by how many boundary ends and rooms they close (counts above). INFERRED from those counts.

**Soma on the station**
1. Screw Attack blocks: 9 of 14 tube ends, 33 rooms. Without a screw stand-in, Fusion's sector-to-sector tubes are
   closed to Soma.
2. One-block tunnels: all 6 passage ends, about 115 rooms. Decided by the unmeasured slide head-check (soma S1).
3. Bomb blocks and chains: 41 and 22 rooms, behind both S2 passage ends.
4. Water and heat: 37 water rooms (21 in Sector 4), 14 lava, acid or heat rooms, 13 cold.
5. Speed-booster blocks and runs: 34 rooms, one tube end (S5 d123).

**Samus in the castle**
1. Water: 203 rooms with water, the Underground Reservoir above all; without Gravity, Fusion's underwater physics
   slow her everywhere there.
2. 16 px crawls: 4 boundary ends, 4.5 % of floor cells: Morph Ball.
3. Malphas and Hippogryph heights: Hi-Jump or Space Jump (1 end, and shafts castle-wide; not counted per room).
4. Breakable walls and weapon-hit objects (18 walls, 359 candles, unnamed switches): need the entity proxy, without
   which her shots touch nothing.
5. Soul-only flags: the true ending's three souls and any time-stop or barrier gates: need a seed rule, not an item.

## 6. Not done, and what to do next

- Six ends tried in the emulator by the verifier (section 7); the rest not. The Fusion model under-counts (S1 room 20, section 3.1); the Aria model treats objects as
  air and both heroes as one body.
- **Fusion door-to-door table, first pass (done after the rest, 65 s):** `fusion_gates.py` also writes
  `build/hero-gates/fusion_door_graph.json`, one record per ordered pair of doors in the same room (1,728 pairs over
  the 382 rooms of areas 0-6) with the first cumulative kit that walks it and the abilities it cannot do without.
  First kit: none 756, Morph 146, Bombs 484, Missiles 36, Speed 46, Screw 71, Power Bombs 41, Space Jump 22,
  unreached by any kit 126. Pairs that need: Morph 372, Space Jump 259, Bombs 164, Screw 82, Speed 48, Power Bombs
  48, Missiles 40. VERIFIED as script output; the Bombs figure is inflated because the model lets a ball with bombs
  climb any one-wide shaft (bomb jumping), and "unreached" includes event-locked and one-way places. This is the
  seed logic's starting graph for the station once the per-hero mapping of section 4 is applied. Not done for Aria.
- Unnamed Aria special objects (0x07, 0x0E, 0x0F and others): names from DSVEdit's AoS constants would identify
  switches, moving platforms and the soul-gated objects.
- Elevator ends: the walk cannot leave a shaft; room 2 behind each sector's elevator walks out with nothing by the
  model, and in the emulator for S1. The other five sectors not run.
- Aria 02-13 left (room 02-14): why no exit is found. Room 02-14 is 2 by 2 screens (the walk reads it so) with the end's door at the left of its
  second screen row (`tools/aria_doors.py room 02-14`); the walk may start inside the door frame. Not resolved.

**For the lead (decisions):** how the true ending's three-soul rule is met by Samus; whether Soma gets stand-ins for
Screw Attack, bombs and speed (souls flagged by the seed) or Fusion rooms are edited; the walk results that make the
nine Screw tube ends late-game for both heroes, as the directive of 2026-11-11 foresaw for the Sector 1 tube.

## 7. Independent verification (2026-11-11, second agent)

What was re-measured, and how:

- **Both scripts re-run** into `build/verify-hero-gates/`: `aria_gates.json`, `fusion_gates.json` and
  `fusion_door_graph.json` are identical to the author's (compared by script and `cmp`). VERIFIED. This shows the
  numbers are reproducible, not that the model is right.
- **Aria end labels: wrong side, corrected.** `aria_gates.py` walks `e["neighbour"]` of `tools/aria_bounds.py`, the
  neighbour on the end's own side. m2-boundaries-aria.md 2 and `aria_bounds.py` say a link to `bound-R-left`
  *replaces* that neighbour with the other world, so the arriving hero never enters it: he walks into the opposite
  neighbour. VERIFIED by reading both, and in the emulator: arrival `bound-00-29-left`, holding RIGHT, went 00-29 to
  00-21 (vanilla header 0x0850FC34) and on to 00-20 (0x0850FB9C); the script had filed 00-21 under 00-29-right. Every
  per-end Aria verdict in sections 1, 3.2 and 6 now names the opposite side. Counts (26 / 4 / 1 / 1) do not change.
  The script itself was not changed (its `end` field still uses the old side).
- **Emulator, six ends** (the five asked for plus 03-23 right), `tools/spikes/hero-gates/verify_arrivals.py` and `probe_5_36.py` (5/36), cold-boot arrival per
  end (`--units fusion` or `aria`, no test hooks), one runner session each, under 60 s. Rooms read from RAM;
  screenshots in `build/verify-hero-gates/emu/` and `emu2/`, looked at. Aria runs use Soma (no playable Samus-in-Aria
  image exists), Fusion runs use Samus with no items.

| End | This document says | Emulator result | Verdict |
|---|---|---|---|
| s3-s5-tube-s5 (S5 d83) | open: nothing | 5/37 to 5/36, then down a ladder and out to 5/15 and 5/35. Needed shooting the tube hatch, jumping, climbing down; a plain hold-LEFT walk stalls | **open, VERIFIED** |
| bound-00-29-left (into 00-21) | open: nothing | 00-29 to 00-21 to 00-20 within 900 frames | **open, VERIFIED** (and side correction above) |
| s1-s2-tube-s2 (S2 d127) | blocked: Screw | into 2/33, stops against the right wall; no third room in 900 frames | consistent; not proof of Screw (a scripted walk) |
| bound-00-34-left (into 04-16) | blocked: 16 px crawl | into 04-16 (exit door 0 is at the top, to 04-08); Soma stays on the floor 900 frames, slides (DOWN+A) every 80 frames; hit by enemies, HP 320 to 285 | consistent; not proof, and no crawl gap identified in the screenshot |
| md-s1-elev-s1 | ride delegated; gray hatch; "not walked" | rides in to 1/41, walks on 1/2, 1/1, 1/11 with nothing | **open, VERIFIED**; row corrected (the script's own data said so) |
| bound-03-23-right (into 03-13; extra, `emu3/`) | Hi-Jump / Hippogryph | into 03-13; 1,500 frames holding LEFT, Soma is held up by two axe armors in the screenshot, HP 320 to 125; no other room | inconclusive: enemies, not terrain, stopped the walk |

Disagreements with port-terrain-fit.md and m2-boundaries-fusion.md (sector names there: SRX S1, TRO S2, PYR S3, AQA S4,
ARC S5, NOC S6). Not resolved here unless stated:

1. **Passage ends, arrival pose.** This document: Morph Ball at all 6. m2-boundaries-fusion.md 4 (emulator): from
   md-s2-passage-b-md a fresh Samus rolls to 0/59 and 0/58; from md-s2-passage-b-s2 to 2/60. The model ignores that
   the arrival is in ball pose. Corrected in 3.1.
2. **MD 55 (md-s2-passage-md).** Model: Morph is enough. Emulator (m2): stuck inside the tunnel at blocks;
   port-terrain-fit.md: shot blocks in the tunnel. The model counts shot blocks as free ("every hero can shoot"), but
   a ball cannot shoot. INFERRED model fault: shot blocks inside one-block tunnels need Bombs.
3. **MD 62 (md-s6-passage-md).** Model: Morph, then MD 64 nothing. Emulator (m2): stops at a hatch her shots do not
   open. port-terrain-fit.md: one way (crumble and screw blocks). Three answers; none checked further.
4. **TRO 24, TRO 36, MD 62 one-way.** port-terrain-fit.md calls these passage ends one way by design (crumble over a
   one-wide shaft); this document gives them a kit requirement instead. A one-way end is not "needs X".
5. **S4 d77 (AQA 23).** Model: nothing for one exit. port-terrain-fit.md: not resolved. Emulator (m2): did not leave
   4/23 in 600 frames. Marked disputed in 3.1.
6. **Rooms beyond the tubes.** port-terrain-fit.md cannot resolve SRX 39, PYR 28, AQA 35, NOC 0 even for Samus and
   calls SRX 20 and NOC 5 one way; this document gives each a kit (Morph+Screw, Bombs+Screw, Screw+Space, Bombs+Screw,
   Morph+Screw, Screw). terrain-fit opens breakable blocks, this document does not, so they answer different
   questions; but both cannot be "resolved" and "unresolved" at once: this document's per-room lists are model output,
   INFERRED, not measured.
7. **Fusion tubes for Soma.** port-terrain-fit.md: 12 tube ends fit Soma standing (geometry only). This document:
   Screw at 9 of 14. Not a contradiction (blocks), but section 5's "closed to Soma" depends on whether a screw
   stand-in exists; geometry does not close them.
8. **Aria neighbours.** port-terrain-fit.md: 16 of 32 neighbour rooms fail even for native Soma in its model; here
   31 of 32 pass for "soma-none". Different start points and jump budgets (6 cells there, 8 here, ASSUMED). Both
   agree on 05-01 needing the ball for Samus (terrain-fit names it by the door: "beyond 00-27's right door", i.e. the
   arrival end 00-27-left).
9. **Elevators.** port-terrain-fit.md: all 14 fit standing. This document's table said the sector-side ones were not
   walked; its JSON says room 2 exits with nothing, and the emulator agrees for S1. For the 6 MD elevator rooms the
   JSON gives the end room itself first kit "Bombs" and "Space Jump needed", while the table says "nothing": the walk
   starts inside the shaft and cannot leave it, so that field is a model artefact (INFERRED); the rooms beyond walk out
   with nothing.

Remains unproven: the other 27 ends in the emulator; every "blocked" verdict (two consistent scripted walks prove
nothing about which item opens them); Samus in Aria (no playable image, so no Aria end has been tried with Samus);
whether Soma's slide is available at new game (port-terrain-fit.md: ability bit 1, ASSUMED innate); 02-13 left.
