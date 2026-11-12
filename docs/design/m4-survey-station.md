# M4 survey: the station (Fusion) as a place for the demo's links and starts

> **After the independent verification (2026-11-11, `m4-demo-world.md` section 10).** Four things below were measured
> again and came out otherwise: the navigation pad also seizes Samus when she stands on its middle (she passes only
> while running); Fusion's briefing on the vanilla base does end, after about 42 s of pressing A; Soma walks out of
> the bowl under the platform of 1/41 on either side; and the model is wrong about 1/0, where Soma cannot climb back
> to the upper-left ledge, so his rooms "with no way back" begin there, one door beyond the recharge room.

Status 2026-11-11, stage 4 survey. For the builder who will choose the demo's links and start places. Nothing in
`src/`, `crossings/`, `seeds/` or `layout.json` was changed. Addresses and room numbers are vanilla; a room is written
`area/room` (0 Main Deck, 1-6 the sectors), as in `crossings/fusion.json`.

Two kinds of evidence, and they are kept apart:

- **Model** (INFERRED everywhere): `tools/spikes/demo-survey-station/reach.py`, a whole-station door graph built from
  the block-grid walk of `tools/spikes/hero-gates/fusion_gates.py` (re-run here: `build/hero-gates/`). It is a lower
  bound on what a room asks. It reads the **vanilla** ROM, so it does not know what MARS's base patch changes in a
  room, and it knows nothing of enemies, event locks, water, heat or cutscenes. Output: `build/demo-survey-station/
  reach.json` and `reach.log`.
- **Emulator** (VERIFIED where said): `tools/spikes/demo-survey-station/drive.py`, real key presses through
  `tools/sram_trace.py` on hero-units images cold-booted into one arrival as one hero (mGBA 0.10.5, HLE BIOS; nothing
  on hardware). 17 sessions, each 4 to 8 s of wall clock, at most two at once. Logs, key sequences and screenshots:
  `build/demo-survey-station/<run>/walk.json` and PNGs. I looked at the screenshots named below. Five sessions were
  earlier tries under a name that was run again (`soma-s1-rideout`, `soma-s1-save` twice, `soma-s1-loop`,
  `samus-s1-save`): their files were overwritten, and what they showed is marked "(first try, files not kept)".

Model kits: `soma` = jump 3 blocks (54 px, from `src/soma/soma.c`: 4.95 px/f, gravity 0.227), a one-block gap only
from the ground (slide), shot blocks solid; `samus-all` = the seed's Samus; `samus-none` = a vanilla new game's Samus
(jump 4, no Morph Ball). Hatch level 4 (every colour) on mars-demo, 0 on vanilla.

## 1. Answers in short

1. **The Sector 1 elevator's sector end `md-s1-elev-s1` works for both heroes today, end to end, on mars-demo.**
   VERIFIED: each hero rides in, walks through the navigation room 1/2 into the save room 1/1 (2 doors), saves
   ("Save complete." on screen), walks back, gets on the platform again, presses UP and comes out in the castle
   (through a survey links file). Soma: sessions `soma-s1-loop` (in, save, back) and `soma-s1-reboard` (platform,
   ride, castle). Samus: `samus-s1-save2` (save) and `samus-s1-save` (in, back, platform, ride, castle).
2. **A ride out as Soma into an exit is proved** (`soma-s1-rideout`, `soma-s1-reboard`): after a ride-in he stands in
   Samus's facing pose; UP or DOWN do nothing there (VERIFIED: 20 frames of UP and 400 of waiting, no ride; first
   try, files not kept) until a one- or two-frame LEFT or RIGHT tap; then UP starts the ride (pose 0x17) and about
   140 to 150 frames later he is in the castle as Soma, HP 320 (screenshot `soma-s1-rideout/after-up.png`).
3. **Three things on that route catch Soma** (section 4): navigation pads seize him every time he walks over their
   middle; a save pad only takes a hero who drops onto its top; and the sector-side elevator platform is 48 px above
   the floor, which his 54 px jump clears only from the flat floor.
4. **Story state.** At a cold-boot arrival the event counter (0x03000B87) is 0 on both bases and stayed 0 in every
   session. Security: 0 on vanilla (the arrival record's value), 31 on mars-demo (MARS's bit mask, all five levels).
   VERIFIED by RAM reads at every step. No cutscene, locked hatch or scripted encounter fired on the routes walked.
5. **The docking hall `md-docking-hall` is a sound cold-boot arrival for Samus on both bases** (VERIFIED: she stands
   in 0/3, walks left through the open hatch into 0/6; frames lit, HUD right; `samus-dock-mars`, `samus-dock-vanilla`).
   **The walk from there to the hub was not driven**: 11 doors by the model, starting with a 30-block climb in 0/6.
6. **Vanilla base:** Samus walks the same Sector 1 entrance route with security 0 (VERIFIED: 1/41, 1/2, 1/1, 1/11).
   Soma is seized by the navigation pad in 1/2 and Fusion's own briefing screen had not ended after 1,210 frames and
   40 presses of A (VERIFIED not ended; whether it ever ends was not found out).

## 2. What each hero reaches from each candidate (model)

All of this table is INFERRED (model). "Ends" counts boundary ends reached, the arrival's own included. "No way
back" = rooms reached from which the model finds no walk back to the arrival room (a one-way drop or ledge).

| Candidate | Hero, base | Rooms | Nearest save (doors: path) | Ends | No way back from |
|---|---|---|---|---|---|
| `md-s1-elev-s1` | Soma, mars-demo | 68 | 1/1 (2: 1/41, 1/2, 1/1) | 12: all six elevators, both ends | 29 rooms |
| | Soma, vanilla | 17 | 1/1 (2) | 4: S1 and S2 elevators, both ends | 1/3, 1/4, 2/33 |
| | Samus, mars-demo | 364 | 1/1 (2) | 34 (every end) | none |
| | Samus, vanilla | 19 | 1/1 (2) | 4 | none |
| `md-s1-elev-md` | as above plus the ride | same sets | 1/1 (3: 0/28, 1/41, 1/2, 1/1) | same | same |
| `md-s2-elev-md`, `-s2` | every hero and base | same sets as S1's | 2/1 (3 from the hub; 2: 2/29, 2/2, 2/1) | same | same |
| `md-s3-elev-s3` | Soma, mars-demo | 68 | 3/1 (2: 3/20, 3/2, 3/1) | 12 | 29 |
| | Soma, vanilla | 8 | 3/1 (2) | 2 (this elevator only) | 3/27, 3/28 |
| | Samus, vanilla | 12 | 3/1 (2) | 2 | 6 rooms |
| `md-s4-elev-s4` | Soma, mars-demo | 68 | 4/1 (2: 4/27, 4/2, 4/1) | 12 | 29 |
| | Soma or Samus, vanilla | 16 | 4/1 (2) | 2 | 10 (Soma), 6 (Samus) |
| `md-s5-elev-s5` | Soma, mars-demo | 68 | 5/1 (2: 5/25, 5/2, 5/1) | 12 | 29 |
| | Soma or Samus, vanilla | 6 | 5/1 (2) | 2 | none |
| `md-s6-elev-s6` | Soma, mars-demo | 68 | 6/1 (2: 6/17, 6/2, 6/1) | 12 | 29 |
| | Soma or Samus, vanilla | 7 | 6/1 (2) | 2 | none |
| `s3-s5-tube-s5` | Soma, either base | 4 (5/37, 5/36, 3/37, 3/28) | none | 2 (the tube's two ends) | none |
| | Soma if his swing breaks shot blocks | 32 | 5/29 (4) | 2 | 28 |
| | Samus, vanilla | 18 | 5/29 (4: 5/37, 5/36, 5/15, 5/8, 5/29) | 2 | 14 |
| | Samus, mars-demo | 364 | 5/29 (4) | 34 | none |
| `s1-west-tube` | Soma, either base; Samus, vanilla | 4 (1/49, 1/20, and 3/38, 3/9 across the tube) | none | 2 | none |
| | Samus, mars-demo | 364 | 1/1 (4: 1/49, 1/20, 1/0, 1/11, 1/1) | 34 | none |
| `md-docking-hall` | Soma, mars-demo | 85 | 1/1 (14 doors) | 12 | 67 (the hub and all below: he cannot climb back) |
| | Soma, vanilla | 33 | 1/1 (14) | 4 | 16 |
| | Samus, mars-demo | 364 | 0/58 (4: 0/3, 0/6, 0/48, 0/49, 0/58) | 34 | none |
| | Samus, vanilla | 26, all Main Deck | 0/33 (5: 0/3, 0/6, 0/7, 0/18, 0/70, 0/33) | **0** | none |
| `s1-save-room` | Soma, either base | 4 (1/19, 1/21, 1/29, 1/30) | 1/19 (0) | 0 | none |

Soma's 68 rooms on mars-demo, from any elevator end (the hub joins them): 0/24-0/30, 0/34; 1/0-1/4, 1/11, 1/20,
1/41; 2/0-2/2, 2/29, 2/33, 2/37; 3/0-3/2, 3/20, 3/26-3/28; 4/0-4/6, 4/12, 4/14, 4/16-4/19, 4/24-4/27, 4/29,
4/34-4/38, 4/40, 4/47; 5/0-5/3, 5/25, 5/30, 5/32, 5/33; 6/0-6/3, 6/17, 6/29. The 29 with no way back: 1/3, 1/4,
1/20, 2/33, 3/27, 3/28, 5/3, 5/30, 5/33 and 20 rooms of Sector 4 (4/3-4/6, 4/12, 4/14, 4/16-4/19, 4/24-4/26,
4/34-4/38, 4/40, 4/47). Samus's 364 on mars-demo are all but 18 of the station's 382 rooms. Full lists for every
candidate and kit: `reach.json`.

Every sector's entrance is the same three rooms in a row behind the elevator: navigation room `N/2`, save room
`N/1`, then a recharge room one door further (1/11, 2/37, 3/26, 4/29, 5/32, 6/29). VERIFIED for Sector 1 only.

Two model results I do not trust: (a) "Samus, vanilla, from the docking hall reaches no boundary end" while Soma
with a slide does: the vanilla game itself walks from there to Sector 1 before Samus has the Morph Ball, so the model
loses a way that exists (a one-block gap on the way to the main elevator, room 0/41, is where the two kits part).
ASSUMED a model fault; not walked. (b) Soma's figures treat every hatch as openable by a swing and every pad as
harmless; section 4 says where that fails.

**Main Deck hub ends on mars-demo** (the question asked): by the model all six `md-sN-elev-md` ends are open both
ways to both heroes there, because the lobby hatches that close S3 to S6 on vanilla (levels 1 and 2,
`m2-boundary-facts.md`) open to security mask 31. INFERRED; only `md-s1-elev-md` was driven (as Samus). On vanilla
only `md-s1-elev-md` and `md-s2-elev-md` are open, as the table already says.

## 3. What was walked in the emulator

Frames are counted from power-on (a cold-boot arrival). Key syntax as `drive.py` takes it: `~` adds a B press for 3
frames in every 12; "until" is a `?` step. Positions are Fusion's sub-pixels (64 a block).

**Soma, mars-demo, `md-s1-elev-s1`: arrive, save, come back** (`soma-s1-loop`, VERIFIED):

| Frame | Keys | Result |
|---|---|---|
| 0-330 | none | ride-in ends on the platform, 1/41, x 608 y 1023, facing pose 0x39; his HUD (HP 320, MP 120) |
| 330-483 | `RIGHT~` until room 2 | steps off, opens the hatch with a swing, navigation room 1/2 |
| 483-513 | `RIGHT` until x >= 470 | on the pad's floor, left of its middle |
| 513-557 | `RIGHT+A` 44 | jumps over the middle (x 474 to 738): **not seized** |
| 557-683 | `RIGHT~` until room 1 | save room 1/1 |
| 683-696 | `RIGHT` until x >= 372 | at the floor's edge |
| 696-735 | `RIGHT+A` 20, then `RIGHT` until x >= 604 | in the air over the pad |
| 735-885 | none | lands on the pad: pose 0x20, x 608 y 649; "Save data? Yes/No" |
| 885-1187 | `A` 2, none 300 | "Save complete." (`saving.png`); facing pose |
| 1309-1321 | `LEFT` 2, none 10 | out of the facing pose |
| 1321-1468 | `LEFT~` until room 2 | navigation room |
| 1468-1541 | `LEFT` until x <= 748, `LEFT+A` 44 | over the pad's middle again, not seized |
| 1541-1667 | `LEFT~` until room 41 | elevator room, x 922 y 1215 |

So the nearest save for Soma is 2 doors and about 550 frames (9 s) of walking after the ride-in; the save itself
takes about 300.

**Soma, mars-demo: platform, ride, castle** (`soma-s1-reboard`, VERIFIED): from the platform `RIGHT` until x >= 900
(floor, y 1215); `LEFT` until x <= 836; `LEFT+A` 30: lands on the platform (x 656, y 1023); `LEFT` until x <= 612;
none 10; `UP` 4: pose 0x17 (frame 494); castle by frame 634-644. In `soma-s1-loop` the same jump begun at x 790,
where the floor already slopes down (y 1236), fell 10 px short (y 1063 at its end) and he walked on under the
platform into the bowl below it (y 1343). Whether he walks out of the bowl was not tried (in the first try, files
not kept, he stood on the bowl's left slope at x 478, y 1289 after two jumps there, so its sides are slopes).

**Samus, mars-demo, `md-s1-elev-s1`** (VERIFIED): `samus-s1-save2`: `RIGHT` 2, none 10, `RIGHT~` until room 2 (frame
485; she runs over the pad's middle and is **not** seized), `RIGHT~` until room 1 (627), `RIGHT` until x >= 604 (in
the pit, under the pad's top), none 8, `A` 12: lands on the pad, pose 0x20 (by 823); `A` 2: "Save complete." (by
1125, `saving.png`). `samus-s1-save`: back with `LEFT~` to 1/2 (1401) and 1/41 (1542); `LEFT` until x <= 744, none
6, `A` 16, `LEFT+A` 20: on the platform (x 622, y 1023); `LEFT` until x <= 612; `UP` 4: pose 0x17; castle by 1799
(`castle.png`: Aria's HUD, a small figure at the left door, the HP box reading 198, her 99 energy doubled as
`m3-heroes.md` says it is shown).

**Samus, mars-demo, `md-s1-elev-md`** (hub side; `samus-hub-s1-save`, default links, so the elevator is Fusion's
own; VERIFIED): rides in to 0/28 (x 608, y 639); `RIGHT` 2, none 20, `DOWN` 4: pose 0x17, Sector 1 room 1/41 by
frame 486; then as above to 1/2 (988), 1/1 (1108) and the recharge room 1/11 (2038), where the recharge pad took her
(poses 0x21, 0x38). No save in that session (she stood still at the save room's door).

**Vanilla base** (VERIFIED): `samus-s1-vanilla`: security 0, event 0; the three level-0 hatches of 1/41, 1/2 and 1/1
open to her shots; 1/2 at frame 462, 1/1 at 632, 1/11 at 1222; not seized by the navigation pad while running. No
save was made on vanilla. `soma-s1-vanilla`: the hatch opens to his swing; the pad seizes him at x 608 (pose 0x36);
Fusion's briefing screen (map, "L1-L4 LOCK", an empty text box) was still open at frame 1780. `samus-dock-vanilla`:
0/3, then 0/6 at frame 330, event 0, security 0.

**Docking hall, mars-demo** (`samus-dock-mars`, VERIFIED): 0/3 at x 1888, energy 99, missiles and power bombs on the
HUD, security 31; `LEFT~`: 0/6 at frame 300; she stopped at x 350 at the bottom of 0/6, where the model draws
power-bomb blocks in front of the lower left door. Nothing else of the Main Deck was walked.

**Not run:** any walk from the docking hall to the hub; Soma at any Main Deck end, at any sector but 1, or at
`s3-s5-tube-s5`; Samus at sectors 2 to 6 or at the tube; a save on vanilla; a death, a Continue or a power cycle
after a station save (the units' own checks cover those at room 1/19); the recharge pad as Soma (he stood beside
it); any room with enemies. `make test` was not run: no source or data changed.

## 4. Traps

| Trap | Who | Evidence |
|---|---|---|
| **Navigation pads seize Soma** whenever he walks over the middle (x 608 in 1/2), in either direction, every time. On mars-demo it opens MARS's hint screen (game mode 3, "No traces of your e..."), which was up for about 450 frames with B pressed every 12 (`soma-md-s1`: seized by frame 570, back in play at 1020 in pose 0x3A); on vanilla it opens Fusion's briefing, not seen to end. Samus running across is not seized on either base. Cause not traced: ASSUMED that the pad looks for a standing pose and the Soma unit reports one while he walks | Soma | VERIFIED (`soma-md-s1`, `soma-s1-save`, `soma-s1-vanilla`); avoided by a jump (VERIFIED four times, two of them in the kept `soma-s1-loop`) |
| **A save pad takes only a hero who drops onto its top.** Running or walking through the room at floor and pit level does nothing (Samus in `samus-hub-s1-save` and `samus-s1-vanilla`; Soma in two first tries, files not kept), nor does standing in the pit beside it; a hop onto it does | both | VERIFIED |
| **Sector-side elevator platform** is 3 blocks above the floor with a bowl beneath. Soma's jump clears it by 6 px from the flat floor and not from the slope; a miss puts him under the platform | Soma | VERIFIED one success, one failure |
| **The facing pose after a ride-in** ignores UP and DOWN until LEFT or RIGHT is tapped | both | VERIFIED (Soma); Samus's sessions tapped first |
| `s1-west-tube`: Soma cannot leave the room | Soma | model, and `m3-heroes.md` |
| `s3-s5-tube-s5`: Soma gets two rooms and no save unless his swing breaks shot blocks (not known). A Samus without items can drop into 14 rooms with no way back | Soma; Samus on vanilla | model |
| Docking hall to hub is one-way for Soma (67 rooms below with no way back up) and 14 doors from a save | Soma | model |
| Sector 4 beyond its entrance: 20 rooms Soma can enter and not leave | Soma | model |
| A pickup Soma touches goes to Samus's equipment | Soma | `m3-soma-in-fusion.md`, not re-run |
| Rooms that hurt | both | **not surveyed**. No damage in 1/41, 1/2, 1/1, 1/11 (HP 320 and energy 99 throughout, VERIFIED) |

## 5. Recommendation, ranked

**Where Samus begins.**

1. mars-demo: `md-docking-hall`, where the game itself begins, **once the builder has walked her from there to the hub
   and a save** (11 doors to 0/28 by the model; not driven here). The arrival itself is sound (VERIFIED).
2. If that walk is not made or fails, and on vanilla in any case: `md-s1-elev-md`, the hub. VERIFIED on mars-demo:
   she arrives, rides Fusion's own elevator down and reaches the navigation, save and recharge rooms. On vanilla the
   model gives her 19 rooms and the S1 and S2 entrances from there; from the docking hall it gives her no boundary
   end at all (suspect, section 2).

**Which station ends should carry the links.**

1. `md-s1-elev-s1`: the only end proved for both heroes, in and out, with a save 2 doors away and a recharge room 3
   doors away.
2. `md-s1-elev-md`, its partner, so that the boundary is crossed whole (rule 1 of `m2-mars-seed-bounds.md`; a
   half-crossed elevator rides down into Sector 1 and back up into the castle). It is the hub's door: from it, on
   mars-demo, the model gives both heroes Fusion's own elevators to sectors 2 to 6. Samus VERIFIED here; Soma's
   arrival at this end is covered by the `soma-elevator-mars` check (not re-run), his boarding of a Main Deck
   platform was not driven.
3. For the way back by another boundary: `md-s2-elev-md` and `md-s2-elev-s2`, open on both bases by the model and
   the same three rooms as Sector 1's. INFERRED; walk them before relying on them. `s3-s5-tube-s5` is a Samus-only
   end and a poor one for Soma.

**What would have to be built for better choices.**

- Navigation pads must leave Soma alone unless he asks (the same for vanilla's briefing). Without it every sector
  entrance asks the player to jump a pad he cannot see the reason for. About 0.1 aw, after tracing the cause.
- A surer way onto a sector-side platform for Soma: his double jump on the station, or one step block in the six
  elevator rooms (a data-only room edit). About 0.1 aw.
- The tubes for Soma need the ability-to-soul mapping of `port-hero-gates.md` section 4; until then every tube end
  is Samus's alone.
- The docking-hall start needs the walk to the hub proved on both bases, and on vanilla a decision on the event and
  security the arrival record gives (both 0 today).

## 6. Reproduce

```sh
python3 tools/spikes/hero-gates/fusion_gates.py           # needs build/hero-gates/ to exist; about 65 s
python3 tools/spikes/demo-survey-station/reach.py         # the model; about 20 s
python3 tools/spikes/demo-survey-station/roommap.py 1 41  # a room's clip grid as text, to plan keys
python3 tools/spikes/demo-survey-station/drive.py RUN BASE HERO ARRIVAL 'SEQ' [LINKS]
```

`tools/spikes/demo-survey-station/links-survey.json` is the survey's links file (four station exits into the castle
room `bound-00-29-left`); it is not a world and half-crosses its elevators on purpose. Each run's exact key sequence
is in its `walk.json` under `"seq"`.
