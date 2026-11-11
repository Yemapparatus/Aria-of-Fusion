# Gameplay loop proposal: race-first ("Crossfade")

Lens: racers and seed-of-the-week players. Target: 60-100 minute seeds, little dead time, a goal readable at a glance, a light tracker burden, fun to watch and fair variance.

Stage tags used throughout: **[S1]** natives only, with portals and cross-game items. **[S2]** Samus can visit the castle. **[S3]** Soma can visit the station. An element tagged [S1] works from the first release.

---

## 1. Pitch, and who it is for

**Crossfade** is a race format. One seed holds the castle and the BSL station, joined by four fixed two-way portal doors that sit next to save rooms. Abilities for both heroes are shuffled across both worlds. Every boss in either game drops a **Seal**. Collect **8 Seals, at least 3 from each world**, and both thrones open: Graham on the Top Floor and the SA-X on the Operations Deck. Beat both in either order, then kill the Omega Metroid in the Docking Bay to stop the clock. Seeds run about 75 minutes. The goal fits in one line on a racetime room ("Crossfade 8 Seals"), and one counter on both HUDs tells viewers how close each runner is. A **Live Board** on the pause map shows which areas can hold progression, which keeps a 240-location combined world inside an hour and a quarter.

**Who it is for:**
- The Aria racing community (racetime `aosr`, over 1,200 races, 40-75 minute seeds). Their conventions carry over: Panther first, Casual EXP, Hammer's shop early, objective-based Graham gate, glitchless ruleset.
- The Fusion randomizer community (MARS, Randovania, Archipelago). Their conventions carry over: an open station, security levels as keycards, a go mode before the SA-X, warp to start.
- Weekly-seed players who want one evening's run, and viewers who need to read the race state from a stream overlay in five seconds.

It is not the format for a 3-hour full clear. That is the "Marathon" preset in section 8.

---

## 2. The loop

### Minute to minute
- **Run a world, clear a pocket, read the pickup.** Each pickup message names its owner: "SAMUS: Speed Booster" or "SOMA: Malphas". A racer always knows from the text box whether the item helps here or over there.
- **Decide when to cross.** Portals are ordinary doors next to save rooms, and crossing takes about one second. Each crossing autosaves both worlds. The repeated decision is: "I just picked up two Samus items in the Chapel. Do I cross at the Front Gate now, or finish the Study first?" That decision is the race.
- **Kill bosses for Seals.** A boss is a fixed-size chunk of progress and a visible event for viewers. The HUD Seal counter ticks up on stream.

### Hour to hour (75-minute default)
| Phase | Clock | What happens |
|---|---|---|
| Opening | 0-15 | Both start pockets are open: Castle Corridor for Soma, Main Deck for Samus. Guarantees give each hero a first movement tool. Seals 1-3 come from the cheap bosses (Creaking Skull, Arachnus-X, Manticore, Zazabi-X). |
| Interleave | 15-55 | The ping-pong middle. Cross-placed abilities unlock the deeper portals (Reservoir to AQA, Floating Garden to TRO, Clock Tower to PYR). Portals act as shortcuts into deep areas, so routes differ sharply between runners. |
| Go mode | 50-65 | Seal 8 lands. The Seal counter turns gold on both HUDs. Graham's door and the SA-X's Operations Deck hatch both open. |
| Finale | 60-80 | Twin Thrones: Graham and the SA-X in either order, then the Omega Metroid. The final hit on Omega stops the clock. |

### Narrated example seed (Crossfade preset, [S1])
Settings: 8 Seals, at least 3 per world. Live areas: Castle Corridor and Main Deck (always), plus Chapel, Study, Underground Reservoir, Floating Garden, Top Floor, Sector 2 TRO, Sector 4 AQA and Sector 3 PYR.

- **0:00 Soma, Castle Corridor.** Black Panther is in hand under the Panther-first guarantee. Hammer's shop is at the entrance. The first Castle Corridor pickups give "SAMUS: Missile Data" and a Bullet soul.
- **0:04** Creaking Skull dies. Seal 1 (castle 1).
- **0:06** Front Gate: the east door of the first Castle Corridor save room. One fade, and Samus stands at the Main Deck Concourse Save Station. Missiles are already in her inventory, because the castle pickup wrote into Fusion's save block.
- **0:09** A Main Deck pickup gives "SAMUS: Morph Ball". This is the early-Morph guarantee: Morph is always in the Main Deck or the Castle Corridor.
- **0:12** Arachnus-X dies. Seal 2 (station 1). Its reward is "SOMA: Malphas". The racer now knows the next castle loop is open.
- **0:15-0:22** Elevator to Sector 2 TRO. The Level 1 keycard sits in the TRO security room. Zazabi-X dies: Seal 3 (station 2), reward "SAMUS: Speed Booster". The TRO data room gives "SOMA: Skula".
- **0:24** Samus walks back to the Main Deck, crosses the Front Gate, and Soma comes up in the Castle Corridor with Malphas and Skula.
- **0:26-0:38** Chapel and Study as Soma. Manticore dies: Seal 4 (castle 2). Great Armor dies: Seal 5 (castle 3), reward "SAMUS: Hi-Jump". A Chapel candle gives "SAMUS: Charge Beam". The castle minimum of 3 is met at 0:38.
- **0:40** Skula plus Malphas opens the Underground Reservoir. Soma enters the **Tidewater** portal (the Reservoir save room) and Samus arrives at the AQA save station. With Speed Booster and Hi-Jump, she reaches Serris-X: Seal 6 (station 3), reward "SOMA: Hippogryph". The station minimum is met.
- **0:50** Back through Tidewater. Hippogryph opens the Clock Tower. Death dies: Seal 7.
- **0:55 The route split.** Runner A goes to Big Golem in the Dance Hall. The Dance Hall is a dead area, but its boss still counts as a Seal. Runner B is already in the castle, so B crosses the **Clockwork** portal (Clock Tower save room to PYR) for Samus's Super Missiles first, then backtracks for Yakuza-X. A takes Seal 8 at 0:58. B takes it at 1:01, but now holds Supers, which make the SA-X fight shorter.
- **0:58 Go mode.** Both HUD counters turn gold.
- **1:03** Runner A: Soma climbs the Top Floor and kills Graham. The throne room's back door is now the **Finale Link**, and Samus comes up on the Operations Deck.
- **1:08** The SA-X falls to Charge Beam. Its Core-X flees to the Docking Bay.
- **1:14** Omega Metroid. Samus is knocked to 1 energy, absorbs the SA-X core, gets the Ice Beam, and lands the last hit. The clock stops at 1:14.

The seed had 7 crossings and one meaningful route split, and every stretch of the run ended in a boss or a cross-game unlock.

---

## 3. Character rules

### Who plays where
| Stage | Castle | Station | How the character changes |
|---|---|---|---|
| [S1] | Soma | Samus | The world decides the character. Crossing a portal swaps both world and hero. There is no other swap. |
| [S2] | Soma or Samus | Samus | **Rule: "You stay who you are where you can; otherwise the native takes over."** Samus walking into the castle stays Samus. Soma walking into the station becomes Samus. In the castle, you **tag** at any save room: stand in the save room, press Select, and Soma takes over (or Samus does). |
| [S3] | Soma or Samus | Soma or Samus | The same rule in both directions. Tagging also works at Fusion save stations. |

### Why save-room tagging and not hot-swap
- **Logic stays readable.** A tag point is a known place on the map. The generator models "character X can reach node N" plus "a tag point lies on the path", not every room under every pairing of character states.
- **Engineering is cheap.** A save room is already a full reload point in both engines, so a tag reuses the room reload that already happens there.
- **The race decision is legible.** "Tag now or later" is a visible routing choice in a save room, which commentators can explain.
- **Hot-swap** (Select+L anywhere) becomes an option only after [S3], for casual presets. It is not used in race presets.

### What each character keeps and shares
| Category | Owner | Notes |
|---|---|---|
| Fusion abilities (Morph Ball, Bombs, Power Bombs, Missile Data and its upgrades, beams, Hi-Jump, Speed Booster, Space Jump, Screw Attack, Varia, Gravity) | Samus only, at every stage | Soma never uses Samus's kit. That keeps one item to one meaning. |
| Aria souls and equipment, EXP and level | Soma only, at every stage | Samus never equips souls. At [S2], Samus's castle traversal uses her own items. |
| Security keycards L1-L4 | Shared | [S1]: only Samus meets hatches. [S3]: Soma opens hatches with the same keycards. |
| **Vitals** (default on) | Shared | An Energy Tank found anywhere also gives Soma an HP Max Up, and vice versa. A Missile Tank also gives Soma an MP Max Up. Power Bomb Tanks are Samus-only. This halves combat-readiness variance between seeds. Confirm that Aria's HP and MP Max Up item codes exist in the lead's tables. |
| **Seals** | Shared counter | One number, shown on both HUDs and on both pause maps. |
| Money | Soma | Hammer's shop can stock Samus items (option "Supply Run", section 8). |

**Death and saves** [S1]: crossing a portal autosaves both worlds, as SMZ3 does. A death reloads the last save of the world you died in. A death never rolls back the other world, because that world was saved at the moment you left it.

---

## 4. World connection

### Default: four fixed two-way portals plus the Finale Link
Every portal sits at the door of a save room or save station. That gives three things: a safe autosave point, a tag point from [S2] on, and a guaranteed way back if the arrival area would otherwise trap you (the Aria area-rando softlocks in the Clock Tower without Skula, and the Reservoir pit without Malphas, both become impossible by construction).

| Portal | Castle side | Station side | Role in the seed |
|---|---|---|---|
| **Front Gate** | First Castle Corridor save room, east door | Main Deck, Concourse Save Station | Hub link, open from frame one. Both start pockets touch. |
| **Tidewater** | Underground Reservoir save room | Sector 4 AQA save station, elevator side | Water to water. In logic, it can bring Samus to AQA without the Main Deck's elevator route, and Soma to the Reservoir without crossing the castle. |
| **Overgrowth** | Floating Garden save room | Sector 2 TRO save station | Garden to jungle. Station-side keys can open the Floating Garden early (which normally needs `undine&malphas|hippogryph`). |
| **Clockwork** | Clock Tower save room | Sector 3 PYR save station | Gears to furnace. The deepest pair. A late shortcut both ways. |
| **Finale Link** | Graham's throne room, back door | Operations Deck | Shut until Graham dies. Two-way afterwards. |

- **Fixed by default.** Racers learn four doors once and spend their attention on items. SMZ3's four fixed pairs are the community precedent, and "portal placement is level design".
- **Visible from the start.** Portal doors use a distinct palette (a Fusion-style hatch frame in the castle, an Aria-style arch in the station). Both pause maps show all four portals and what they lead to.
- **Engineering:** an Aria door record whose destination is a sentinel room pointer, hooked to trigger the game switch, using the room-load site `0x0800F71C` and the `TeleportPlayer` pattern. On the Fusion side, MARS's `VariableConnections` door hook at `0x08069508`. [S1]

### Options
| Option | Values | Stage |
|---|---|---|
| Portal set | **Fixed** (default) / **Shuffled pairs**: 4 pairs drawn from a whitelist of save-room doors (castle: Castle Corridor, Chapel, Study, Dance Hall, Inner Quarters, Floating Garden, Clock Tower, Reservoir, Arena; station: Main Deck plus one per sector). The Front Gate always stays in the start pockets. The draw is shown on the map at file start. / **Crossfade Doors**: cross-game area rando over the 34 Aria inter-area doors plus Fusion elevators and sector tubes, for the "Door" race goal. | S1 |
| In-castle area rando | Vanilla (default) / AreaRandom / AreaRandomLite: the community's existing modes, recomputed with portals as fixed edges | S1 |
| In-station shuffle | None (default) / Elevators / Sector tubes, through MARS `elevator_connections` and `sector_shortcuts` | S1 |
| Boss shuffle | Aria Dead-endShuffle on or off. No cross-game boss shuffle, because the engines cannot host each other's bosses. | S1 |

---

## 5. Item pool and item model

### What is shuffled
- **Locations:** about 126 Fusion locations (MARS: 23 major plus 103 minor) and about 118 Aria locations, for roughly 244 in total.
- **Progression in the race preset, about 33 items:**
  - **Samus (21):** Missile Data, Super Missile, Ice Missile, Diffusion Missile (filler-class), Morph Ball, Bombs, Power Bombs, Charge, Wide, Plasma, Wave, Ice Beam, Hi-Jump, Speed Booster, Space Jump, Screw Attack, Varia, Gravity, plus keycards L1-L4.
  - **Soma (12 movement tokens):** Backdash, Slide, Malphas, Kicker, Hippogryph, Galamoth, Flying Armor, Giant Bat, Black Panther, Undine, Skula, one Rush soul.
  - **Removed from progression:** Ancient Books 1-3 and the three Dracula souls. The Graham gate is Seals (section 7). The books return as hint items (below).
- **Filler:** tanks, Aria gear, money, consumables and non-progression souls, with the community's depth weighting (`weight=2.5`).
- **No soul-drop RNG in logic.** Progression souls are pickups, never random enemy drops (the aos_rando statue approach, and the soul guarantee in Fuse's randomizer).

### Cross-game placement rules (fairness)
- **Cross ratio:** 35-55% of each hero's progression is placed in the other world. Below that, the seed plays as two separate games. Above it, the seed is all ping-pong.
- **Crossing band:** the generator computes the minimum number of portal crossings on a shortest beatable route and rejects seeds outside **5-10**.
- **Both worlds productive in sphere 1:** each start pocket has at least 4 reachable checks before any crossing.
- **No dead hand-off:** a cross-world item is never the only unlock for its own portal (for example, Skula must not sit behind the Tidewater portal when Tidewater is the only route to it).
- **Live Board:** progression appears only in live areas (section 6).

### What an item means to each character
| Item | [S1] | [S2] Samus visiting the castle | [S3] Soma visiting the station |
|---|---|---|---|
| Space Jump | Samus flight | Counts as Aria `fly` / `fly_high` (Clock Tower and Top Floor verticality) | Unused by Soma |
| Hi-Jump | Samus | Counts as `dj` (double-jump-height ledges) | Unused |
| Morph Ball | Samus | Counts as `slide` (Dance Hall gaps), if Aria gaps are at least 16 px; confirm Aria's collision cell size in mGBA | Unused |
| Gravity Suit | Samus | Counts as `swim` (Skula); Space Jump or Gravity counts as Undine surfaces | Unused |
| Speed Booster, Screw Attack | Samus | Push through the Forbidden Area waterfall (`rush`); needs custom waterfall collision | Unused |
| Galamoth | Soma | **Shared** "Chrono Seal": Samus also passes Chronomage's time stop | Shared |
| Black Panther / Rush | Soma | Soma | Breaks Fusion speed-boost and screw-attack blocks |
| Skeleton Blaze / Giant Bat | Soma | Soma | Passes morph tunnels |
| Bullet souls (MP) | Soma | Soma | Missile blocks and Gadora eyes (attack class to `WEAKNESS_MISSILES`) |
| AoE guardian soul class | Soma | Soma | Power Bomb blocks and the PB Geron |
| Skula / Undine | Soma | Soma | AQA water / lava surfaces |
| Keycards | Samus | Samus | Shared with Soma |
| E-Tank / HP Max Up | Shared (Vitals) | Shared | Shared |

Rule for stage 3: Fusion's ladders and ledge grabs stay **Samus-only edges** in logic. The race design does not wait on room edits.

### Early-game guarantees (all [S1])
- **Panther first:** Black Panther in the first three Castle Corridor checks (the community's `panther=FirstAlways`).
- **Missiles and Morph early:** Missile Data and Morph Ball are both in the Castle Corridor or Main Deck pockets. This is SMZ3's "Morph: Early" lesson.
- **Start kit:** Samus has Level 0 access and 2 E-tanks' worth of energy (MARS starting items). Soma has a random low-mid weapon, the Rare Ring and Casual EXP.
- **Hammer at the entrance,** Unlocked 3k.

### Hints
- **Fusion's Navigation rooms** (MARS `navigation_text`) and **Aria's Ancient Books** (three pickups, now hint items) give hints only about the **other** world: "The Reservoir hides SAMUS: Gravity Suit". Reading one is worth a crossing.

---

## 6. Progression and pacing

### How the seed opens
- **Sphere 0:** both start pockets plus the Front Gate. That gives two worlds' worth of opening checks and three cheap bosses: Creaking Skull, Arachnus-X, and Manticore once the Chapel is open.
- **Spheres 1-3:** the first cross-world unlocks open the three deep portals. Portal arrivals act as shortcuts: Samus can reach AQA by walking through the Reservoir, and Soma can reach the Floating Garden from TRO. In SMZ3 this is what makes routes diverge between runners.
- **Go mode at about 50-65 minutes.** Eight of 19 Seal bosses (11 Fusion: Arachnus-X, Charge Core-X, Zazabi-X, Serris-X, B.O.X., Mega Core-X, Yakuza-X, Nettori-X, Nightmare-X, B.O.X. 2, Ridley-X; 8 Aria: Creaking Skull, Manticore, Great Armor, Big Golem, Headhunter, Death, Legion, Balore). Racers pick the 8 cheapest on their route.

### How stuck stretches are avoided
1. **The Live Board.** At file start the pause maps mark live areas; dead areas hold only filler. The default is 9 live out of 18 (Castle Corridor, Main Deck, and 3 sectors plus 4 castle areas drawn by the seed). Bosses in dead areas still drop Seals, so dead areas are not fully dead, and a racer may raid one for a Seal. The board is OoT's barren hints made into a rule, and it is the main lever that keeps a 244-location world at 75 minutes.
2. **8 of 19 Seals.** There is never one specific boss blocking the run. When one route stalls, another boss is usually open.
3. **Two-way portals at save rooms,** plus **warp to start in both games**: Aria's `telestart` (L+Select) and MARS's Warp to Start. Both start points are one room from the Front Gate, so a racer is never more than about 30 seconds from the hub.
4. **Logic never asks a racer to enter an area without a way out** (the community generator's standing rule). Portal edges make this easy, because every portal is a way back.
5. **Hints point across worlds,** so an unproductive pocket ends with a reason to cross.
6. **Generator rejection.** A par estimator walks the spoiler route, sums travel per area, boss time and crossings, and rejects seeds outside the preset's time band (Crossfade: estimated 65-90 minutes).

### What "go mode" looks like on stream
- The Seal counter turns gold on both HUDs.
- A one-line message: "The thrones are open."
- Both final gates now show on the pause map as open.

---

## 7. Win condition and optional goals

### Default: Twin Thrones
1. **Collect 8 Seals, at least 3 from each world.** Each boss in either game drops one Seal on death. The per-world minimum keeps both communities' skills in the race and stops a Fusion specialist from skipping the castle (or the reverse).
2. **Thrones open:**
   - **Graham** (Top Floor): his door stays shut until the Seal count is met. This generalises the community's `grahm=SoulBossObjectives` / `AllBosses` gate. The equip check at `0x080D4CF0` is replaced by a Seal check. There is no bad-ending trap: beating Graham always opens the Finale Link.
   - **SA-X** (Operations Deck): MARS spawns the SA-X in go mode by comparing the Infant Metroid count to `RequiredMetroidCount`. Write the Seal count into that counter and set the requirement to N.
3. **Beat both, in either order.** Graham at [S1] is fought by Soma. The SA-X at [S1] is fought by Samus. At [S2]/[S3], any hero who reaches the throne can fight.
4. **Omega Metroid** (Docking Bay) unlocks when both thrones fall. **The timer stops on the final hit on Omega.**

Timing: from Start on Aria's name entry (castle start) to the final Omega hit. This mirrors the `aosr` convention of name entry to the final hit.

### Optional goals (presets or race variants)
| Goal | Description | Typical length |
|---|---|---|
| **Seal Sprint** | 5 Seals (at least 2 per world), then Graham or the SA-X, whichever you reach first, then Omega | 45-60 min |
| **Long Night** | Twin Thrones plus Julius and Chaos in the Chaotic Realm (Chaos replaces Omega as the end, or both are required) | 100-130 min |
| **Crossed Hunt** | 12 of 20 "Relics": Infant Metroids in the station, Dracula soul shards in the castle, mixed across both worlds; then the SA-X then Omega | 70-90 min |
| **All Seals** | 19 Seals, no Live Board | 2-3 h, not a race default |
| **Door Crossfade** | Twin Thrones with cross-game area rando | 80-110 min |

---

## 8. Seed length target, presets and options

**Target:** 75 minutes for a competitive racer, with a band of 65-90 enforced by the par estimator. Casual players should expect about 2-2.5 hours.

### Presets
| Preset | Seals | Live Board | Portals | Swap rule | Stage | Est. race time |
|---|---|---|---|---|---|---|
| **Crossfade** (flagship) | 8 (3/3 minimum) | 9 of 18 | Fixed | World decides | S1 | 70-85 |
| **Seal Sprint** | 5 (2/2) | 7 of 18 | Fixed | World decides | S1 | 45-60 |
| **Tag Team** | 9-10 (3/3) | 9 of 18 | Fixed | Tag at save rooms | S2 / S3 | 70-90 |
| **Door Crossfade** | 8 | 10 of 18 | Cross-game area rando | World decides | S1 | 80-110 |
| **Long Night** | 8 plus Julius and Chaos | 11 of 18 | Fixed | Per stage | S1 | 100-130 |
| **Marathon** | 19 | Off | Shuffled pairs | Per stage | S1 | casual |

**Retune at every stage.** Each stage widens the logic. At [S2], Samus with Space Jump becomes a second key to every castle vertical gate. Wider logic makes seeds shorter, so Tag Team raises the Seal count to hold the length. Recalibrate presets from real race times after each stage ships.

### Option list
- **Goal:** Seal count (3-19), per-world minimum (0-5), finale (Twin Thrones / either throne / Long Night / Hunt).
- **Live Board:** off / on, with live-area count; start pockets always live.
- **Portals:** fixed / shuffled pairs / cross-game area rando; an in-castle AreaRandom / Lite option; Fusion elevator and tube shuffle.
- **Cross ratio** band, and **crossing band**.
- **Start world:** Castle (default) / Station / Random (announced on the seed page).
- **Guarantees:** Panther first; early Morph and Missiles; starting E-tanks.
- **Shared items:** Vitals on or off; Keycards shared ([S3]); Chrono Seal shared ([S2]).
- **Enemy rando:** within each game only. Aria `RandomPM20`-style (default on, as in current `aosr` presets). Fusion MARS `random_enemies.py` when it is wired in (default off). There is no cross-game enemy mixing.
- **Combat:** Aria EXP curve (Casual default), Fusion energy per tank, hazard damage, rescale strength at [S2]/[S3].
- **Hammer "Supply Run":** Hammer's shop also sells one Missile Tank and one Energy Tank for Samus, bought with Soma's gold. This is cheap at [S1] because the shop simply grants a cross-game item.
- **Swap rule** ([S2]+): world decides / tag at save rooms / hot-swap (casual only).
- **Logic tiers:** the community's AreaTechTiers2-like tiers for Aria; Randovania-style trick levels for Fusion (wall jumps on, shinesparks Beginner).
- **QoL:** obfuscated pickups (off in Crossfade, so owner names are readable), soul compass (`majctr`), fast doors and elevators (MARS QoL), cutscene skips.
- **Seed hash:** a combined hash shown on both games' file screens, generalising Fuse's naming-screen markers and MARS's `seed_hash`.

### Race rules suggestion
- Emulator rules from `aosr`: BizHawk (mGBA core) or mGBA; no savestates or fast-forward.
- Aria side follows SRC Glitchless (bans as in `aosr`).
- Fusion side allows wall jumps and shinesparks and bans memory corruption.
- An approved autotracker reads the shared cross-game RAM block (see section 10).

---

## 9. What each delivery stage needs, and what remains if stage 3 never ships

### Stage 1: natives only (the format is complete here)
- Four fixed portals plus the Finale Link. This needs the warm-reboot switch with an SRAM handoff, autosave on crossing, and a distinct portal door graphic in each world.
- Cross-game pickups:
  - In Aria: a new item type in the pickup entity that writes to a shared block.
  - In Fusion: new `Upgrade_*` IDs for souls in MARS `ObtainUpgrade`, with an owner-tagged message.
- **Seal system:**
  - Aria boss-defeated flags (`0x0200037E`, inferred) and MARS major-location bits feed one counter.
  - The counter is mirrored into MARS's Infant Metroid counter.
  - Graham's door check is replaced.
- **HUD Seal counter** in both games, and a **Live Board and portal overlay** on both pause maps.
- **Relay Board:** each game's pause screen shows the other hero's progression icons, so the race can be run from the screen alone. diamondsoul's QoL already has an in-game tracker feature, which is a starting point.
- Generator: combined logic (Fuse-style items → skills → edges for Aria, Randovania's Fusion database for Fusion), cross ratio, crossing band, par estimator, hint text.

**Is it fun at [S1]?** Yes. It is the SMZ3 loop with better pacing tools: two heroes, two worlds, one Seal race, and a two-throne finale. Every race preset except Tag Team ships at [S1].

### Stage 2: Samus visits the castle
- Samus in the castle, plus the castle tag rule (Select at a save room).
- Samus castle logic: Space Jump to `fly`, Hi-Jump to `dj`, Morph to `slide`, Gravity to `swim`, Speed/Screw to `rush`, and the shared Chrono Seal.
- Combat rescaling of Samus against Aria HP.
- Graham fightable by Samus.
- **Adds to the race:** two keys for every castle lock. Racers now choose which hero clears which castle area. Samus crosses rooms about twice as fast as Soma walking but cannot use souls or level up. That is a real trade-off and watchable. The **Tag Team** preset ships here, with the Seal count raised to hold length.

### Stage 3: Soma visits the station
- Soma in the station.
- Soul-to-Fusion-gate mapping: attack class to weakness bits, Panther and Rush to speed and screw blocks, slide and bat to morph tunnels, bullet souls to missile blocks.
- Keycards shared.
- Ladders and ledge grabs stay Samus-only edges.
- Tagging at Fusion save stations.
- EXP from Fusion enemies, scaled.
- **Adds to the race:** symmetry. Both worlds become two-key worlds, and tag routing becomes the central skill.

### If stage 3 never ships
- Crossfade, Seal Sprint, Long Night, Hunt and Door Crossfade are all complete at [S1].
- Tag Team at [S2] works in its asymmetric form: the castle is the shared playground (two heroes) and the station stays Samus's. Racers get "send Samus into the castle" without the reverse. That is still a full race format, and the asymmetry is explainable in one sentence.
- No race preset depends on Soma in the station.

---

## 10. Failure modes and how the design counters them

| Failure mode | Where it comes from | Counter |
|---|---|---|
| **Ping-pong fatigue** (too many forced crossings) | SMZ3's "very draining" feedback | Crossing band of 5-10 on the shortest route; portals at save rooms with a 1-second fade; warp to start in both games returns to the hub |
| **Early stuck stretch** | SMZ3's sword-in-SM and Morph-deep seeds | Panther first, early Morph and Missiles, at least 4 sphere-1 checks per world, three cheap bosses in sphere 0 |
| **Tracker burden** | SMZ3 "tracker virtually requisite" | Owner-tagged pickup text, HUD Seal counter, Relay Board on both pause screens, Live Board, fixed portals; a documented RAM block for PopTracker autotrackers |
| **Length variance** | 244 locations, two speed scales | Live Board, 8-of-19 Seals, par-estimator rejection band, retuned presets per stage |
| **One community dominates** | Aria racers fluent in the castle, Fusion racers in the station | Per-world Seal minimum (3/3), hints that point across worlds, cross ratio of 35-55% |
| **Soul-drop RNG** | Aria souls are random drops | Progression souls are pickups; Dracula souls are removed from progression |
| **Bad-ending and point-of-no-return traps** | Graham without the three souls; Fusion Navigation rooms after Ridley; Chaotic Realm | Graham gate replaced by Seals (no wrong ending); MARS removes Navigation lockouts; Chaos only in Long Night |
| **Softlock on portal arrival** | Aria area-rando softlocks (Clock Tower without Skula, Reservoir pit without Malphas) | Every portal is two-way and lands in a save room; logic never sends you into an area you cannot leave |
| **Death desyncs worlds** | Two independent saves | Autosave both worlds on crossing; a death reloads only the current world |
| **Visiting trivialises the castle** ([S2]) | Samus's Space Jump answers every vertical gate | Samus's kit is shuffled like everything else; the Seal count is raised in Tag Team; Galamoth and the waterfall still need shared items |
| **Combat swings** | 10x HP scale; Fusion energy versus Aria damage | Vitals shared; Casual EXP; rescaling at [S2]/[S3]; Fusion energy-per-tank option |
| **Viewers lose the plot** | Two games and two heroes | Readable goal, a Seal counter that turns gold, distinct portal doors, a two-throne finale whose order differs between runners |
| **Live Board feels like hand-holding to Aria veterans** | They are used to full exploration | Board is a toggle; dead-area bosses still pay Seals; Marathon and Door presets run without it |

---

## 11. Why this is fun, in plain words

- **You always know what you are chasing.** One number climbs to 8, and then two thrones open.
- **Every pickup is a small decision:** "That was a Samus item. Do I go now?" The portals are close, so the answer is often yes, and the swap feels like a rush rather than a chore.
- **Bosses are the heartbeat.** Nineteen bosses across two classic games, and you only need eight, so you choose your fights.
- **The finale belongs to both games.** You climb to Graham as Soma, step through his throne room into the Operations Deck, outrun the SA-X as Samus and finish on the Omega Metroid. Two last levels, played back to back.
- **Races split visibly.** Two runners can be one Seal apart and on opposite sides of the portal. One goes for Big Golem, the other for Yakuza, and the stream can show both choices.
- **Each stage adds something.** Stage 1 is a tight crossover race. Stage 2 lets Samus loose in the castle. Stage 3 sends Soma through the station's hatches. The format and the goal do not change, only how many keys fit each lock.
