# Gameplay loop proposal: "Twin Eclipse" (adventure-first)

Lens: the solo adventurer. A long, save-and-return, two-world exploration where discovery, build variety and two entangled heroes matter more than the clock.
Sources: research reports 00, 02, 04, 05, 08 and 11 in `docs/research/`. Where a claim depends on something unverified there (for example Aria's collision cell size or exact door indices), this document says so.
Stage tags: **[S1]** natives only (portals plus cross-game items), **[S2]** Samus can visit the castle, **[S3]** Soma can visit the station. **[S1+]** means it ships at stage 1 and grows later.

---

## 1. Pitch, and who it is for

**Pitch.** A solar eclipse over Dracula's castle lines up with the BSL station's orbit over SR388, and certain doors in each world now open onto the other. Soma Cruz absorbs the souls of monsters; Samus absorbs the Core-X of parasites. Two hunters of the same kind, each holding pieces of the other's power. You play one long adventure across both worlds. Soma finds Samus's Space Jump sealed in the Clock Tower; Samus pulls one of Dracula's three souls out of a frozen Sector 5 specimen. Bosses in one world echo bosses in the other, so a wound dealt on the station is still bleeding in the castle. Hint-givers in each world talk about the other. The seed ends when both heroes have met their destinies: Soma defeats Chaos and Samus destroys the Omega Metroid, joined at the end by a final Eclipse door between the Top Floor and the Operations Deck.

**Who it is for.**
- Players who finished both games years ago and want to rediscover them together, not race them. A seed takes several evenings, with the save file as the bookmark.
- Aria randomizer regulars who want a "Long Night" format next to their 40-75 minute race seeds (the lead's community). The **Evening** preset (section 8) is raceable; the default is not tuned for racing.
- Fusion randomizer players (MARS, Randovania, Archipelago) who know the open BSL and want a second world bolted on.
- Not for: players who want SMZ3-style planning density with a tracker open. The design works to keep tracking light (section 10).

---

## 2. The loop

### Minute to minute
- **Native play, unchanged in feel.** Soma in the castle plays exactly like Aria: kill, collect soul drops, read the map, find candles and breakable walls. Samus on the station plays exactly like open-world MARS Fusion: shoot blocks, find tanks, open hatches by security level. Neither game's moment-to-moment feel is diluted. That is the adventure promise.
- **Pickups now carry two meanings.** Every pickup is either *yours* or *theirs*. A pickup for the other hero shows the other game's icon (MARS already supports custom sprites and messages on Fusion locations; Aria needs a new item type, report 11 §4.2) and a two-line message: "SPACE JUMP - sent to Samus." The cost of finding it is paid in this world; the payoff arrives in the other. That delay is what makes you want to cross.
- **Doors are worth a second look.** A Resonance door looks like an ordinary door. The first time you pass through one, its pair appears as a pin on both world maps. Discovering a portal is a reward in itself.

### Hour to hour
The loop is **delve, stall, cross, unlock, return**:
1. You push one world until it stalls ("I need Hippogryph" or "I need Super Missiles").
2. You remember a Resonance door near the frontier and cross. The other hero arrives with the gifts you found for them since their last visit.
3. That world opens up with those gifts. Somewhere in it you find what the first hero needed.
4. You cross back, often through a different portal than the one you used. Portals are shortcuts as well as links: the Reservoir/AQA pair puts you deep in the castle without walking down.

A single cycle should take 20-45 minutes. A 4-hour seed has 6-9 cycles, which matches SMZ3's "several trips" interleaving without its planning load.

### Narrated example seed (Grand Tour preset, stage 1, about 4 hours)
Settings: start as Soma in the castle; six Resonance pairs (Arrival known at start, four to discover, plus the Eclipse link); 40% entwine ratio; 8 of 12 Infant Metroids required; the three Dracula souls placed anywhere in either world; echo bosses on (75%); cross-hints on; Casual EXP.

- **0:00 - Castle Corridor.** Soma starts with a random red soul (Skeleton) and a low-to-mid weapon. Three rooms east, a pickup flashes in Fusion orange: "MISSILE DATA - sent to Samus." The Arrival door, next to the first Castle Corridor save room, already shows a blue pin on the map labelled "Main Deck."
- **0:15 - Creaking Skull.** Soma wins and the message reads "Echo: Arachnus-X weakens." He reaches the Chapel and beats Manticore, which drops Malphas (double jump). He stalls at the Study approach, which needs a long jump. The map shows nothing else reachable.
- **0:35 - First crossing.** The Arrival door fades, and Samus stands in the Main Deck by the Sector Hub with the Missile launcher Soma found. Arachnus-X starts at 75% HP because of the echo, and dies to missiles. Its Core-X holds "SKULA - sent to Soma." The Sector 1 SRX Navigation terminal is now a cross-hint giver: "In the castle's Floating Garden, something waits that will let you roll." That is her Morph Ball, in Soma's world.
- **1:00 - SRX.** Samus finds Charge Beam and the Level 1 keycard, then walks through an unremarkable hatch beside the Chozo ruins. The screen fades into the Chapel's lower hall: the Ruins pair. A new pin appears. She did not choose to cross. The door chose for her, which is what discovery should feel like.
- **1:05 - Back as Soma.** He now has Skula and drops into the Underground Reservoir. In the eastern Reservoir he finds "MORPH BALL - sent to Samus" and the Deep Water portal to Sector 4 AQA. He also finds Ancient Book 1, which names where one Dracula soul is: "a cold vault aboard the station" (Sector 5 ARC).
- **1:30 - AQA as Samus.** She arrives low in Sector 4 with Morph Ball and is underwater without Gravity, so the visit is short. She takes the reachable tanks and an Infant Metroid (2/8), then finds "BLACK PANTHER - sent to Soma." She returns through the same door.
- **2:00 - The middle game.** Panther and Malphas open the Dance Hall and Inner Quarters for Soma. Big Golem falls, so B.O.X. 2 will be wounded. Soma finds Speed Booster and Super Missile data. Samus, with Supers and Speed, clears Sector 3 PYR (the Inferno pair opens into the Arena) and kills Nightmare-X in ARC. The vault in ARC holds the Dracula red soul from Book 1's hint. Infant Metroids reach 6/8, two of them found by Soma in the castle.
- **3:00 - Late game.** Soma, with Hippogryph and Undine, reaches the Top Floor. The Graham gate shows two of three Dracula souls. The third is in Sector 6 NOC (a NOC Navigation terminal hinted "the night sector"). Samus gets it, along with Infant Metroids 7 and 8.
- **3:20 - Eclipse.** Both destinies are now open, and a message in both worlds says "The eclipse is total." The Summit/Eclipse link opens between the Top Floor and the Operations Deck. Soma beats Graham (true path), then Julius. Because Julius fell, the SA-X is wounded. He crosses the Chaotic Realm and kills Chaos: "Soma's destiny is fulfilled."
- **3:40 - Finale as Samus.** Soma walks into the Eclipse door on the Top Floor and Samus walks out on the Operations Deck. SA-X starts at 75%. The escape timer starts at the Docking Bay hangar (MARS open escape). Omega Metroid. Shared credits roll for both heroes, and the combined in-game time selects the ending picture.
- **About 3:55.** Done over three evenings, each started from the single save file.

At stage 2 the same seed adds a choice: at 2:30 the player could bring Samus through the Inferno door into the Arena and Space Jump to a Top Floor ledge long before Soma has Hippogryph (sections 3 and 9).

---

## 3. Character rules

### One rule that scales across all stages: the Relay rule
> When the hero walks through a Resonance door, they keep their body if they are allowed in the destination world. Otherwise the destination world's native takes over at that door.

- **[S1]** Only natives are allowed, so the world defines the hero. Castle means Soma; station means Samus. Crossing a portal always swaps heroes. There is no menu, no choice and no new UI.
- **[S2]** Samus is allowed in the castle. If Samus goes through a station-to-castle door, she stays Samus. If Soma goes through a castle-to-station door, Samus takes over (Soma cannot visit yet). Holding **L while passing a portal** forces the native: Samus walks into a castle door and Soma steps out.
- **[S3]** Both heroes are allowed everywhere. Portals keep your hero by default; hold L to hand over to the native.

### Tagging at save rooms [S2+]
- In any world where both heroes are allowed, a save room (Aria save statue rooms; Fusion save stations from S3) offers "Call Soma" or "Call Samus" after saving.
- The other hero arrives in that save room. The hero who leaves "rests" there in the fiction; mechanically they have no position, and the next tag places them at whichever save room you use.
- Why save rooms and not anywhere: they are already safe, already transition-like, and technically cheap (the research frame lists save rooms and world transitions as the easy switch points). Switching anywhere would also collapse logic to "the union of both movesets everywhere" and remove the "which hero is right for this region?" decision that gives the visiting stages their build variety.
- **Not proposed:** free switching from the pause menu. It could become an S3-only accessibility option ("Tag anywhere, 60 s cooldown"), but it stays off in every adventure preset.

### Destinies [S1 by construction, an option from S2]
- Default "Destinies bound": Chaos must fall to Soma, and the Omega Metroid to Samus.
  - At S1 this is automatic.
  - At S2 the door into Graham's chamber refuses Samus ("Only the heir may pass"). That is a single character check on one door.
- The option "Free destinies" [S2] lets Samus fight Graham and Chaos. The Graham gate then checks carried Dracula-soul tokens as flags instead of equipped souls, as report 08 §4a requires.
- "Swapped destinies" [S3]: Soma faces the SA-X and Omega; Samus faces Graham and Chaos.

### What each hero keeps, and what is shared
| Kept per hero (never shared) | Shared ("the Bond") |
|---|---|
| Samus: energy, E-tanks, missile and PB capacity, beams, suits, movement upgrades | Delivery of cross-game pickups (an item found by one hero for the other) |
| Soma: level and EXP, HP/MP, equipment, gold, every soul collected, the equipped set | Security keycards L1-L4 (character-agnostic; they matter to Soma only at S3) |
| Each world's own map and visited rooms | Infant Metroid count; Dracula-soul tokens (see section 5) |
| Each world's last save point | Discovered Resonance pins, shown on both maps |
| | One save file holding both games; one combined in-game time |

Optional sharing ("Shared vitality", off by default, [S1]): an E-tank also grants Soma an HP Max Up, and a Missile tank also grants an MP Max Up. This is OoTMM's `sharedHealth` idea. It is cheap because at S1 it is only a write into the other game's save block.

---

## 4. World connection

### Resonance doors
- Ordinary-looking doors (Aria doors; Fusion hatches) that warm-reboot into the other game at a paired door (report 00 §5.3: SRAM handoff).
- **Two-way, paired, fixed for the seed.**
- **Placement rule:** each endpoint is no more than 2 rooms from a save room (an Aria save statue room, or a Fusion save station or recharge room). This keeps the autosave-on-crossing checkpoint (section 10) safe, and means every crossing starts a save-and-quit-friendly session.
- **Logic:** each side has its own entry requirements. The Deep Water door needs Skula on the castle side and nothing on the AQA side. The generator treats a pair as two directed edges, so a portal can be a one-way-in-practice shortcut early and a full link later. SMZ3's portals do this deliberately (Lower Norfair without Gravity); here it is level design.
- **Visibility:**
  - Default "Discover": the Arrival pair is shown at start; the others appear on both maps the first time you pass through either side.
  - Option "Known": all pins shown at start.
  - Option "Hidden": pins never shown, for players who want to draw their own map.

### Candidate pairs
Ten thematic candidates. Door indices must be checked against the Randovania Fusion database (`door_idx`), the cvaos `entrance_info.csv`, and the inter-area door table from report 11 §2.5. MARS has moved several doors and Gerons for entrance rando (report 02), so hatch states must be rechecked against the current MARS base.

| # | Name | Castle side | Station side | Role |
|---|---|---|---|---|
| 1 | Arrival | Castle Corridor, a door beside the first save room east of the start | Main Deck, a hatch off the Sector Hub corridor near the first save station | Always on, open from minute 0 |
| 2 | Ruins | Chapel, lower hall (the Castle Corridor-Chapel transition side) | Sector 1 SRX, Chozo ruins near the SRX Navigation room | Early |
| 3 | Greenhouse | Floating Garden | Sector 2 TRO, jungle near the TRO save station | Early to mid |
| 4 | Deep Water | Underground Reservoir, eastern part | Sector 4 AQA, lower basin | Water-gated on both sides (Skula / Gravity) |
| 5 | Frozen Time | Clock Tower | Sector 5 ARC | Mid. Pairs Death with Nightmare-X |
| 6 | Inferno | The Arena, near the save room above which AoSR already adds a platform | Sector 3 PYR | Mid. Heat-gated on the station side (Varia) |
| 7 | Night | Underground Cemetery | Sector 6 NOC | Late. Pairs Legion with Nettori-X |
| 8 | Archive | Study | Habitation Deck | Mid. Library and specimen habitat |
| 9 | Restricted | Forbidden Area | Restricted Lab (Main Deck Restricted Zone) | Late. Off by default (Saga only) |
| E | Eclipse (Summit) | Top Floor, the corridor before Graham's chamber | Operations Deck, the hatch before the SA-X room | Opens only at go mode; the finale link |

**Defaults:**
- Grand Tour: #1 + 4 of #2-#8 drawn per seed + E = 6 pairs.
- Short Story: #1 + 3 = 4 pairs, all known.
- Saga: #1 + 6 + #9 + E = 9 pairs.

**Option "Resonance shuffle":**
- `thematic`: the default; draws from the table.
- `random`: any Aria inter-area transition door paired with any Fusion sector hatch within 2 rooms of a save.
- `full`: also mixes Aria area transitions and Fusion elevators and tubes into one cross-game pool, in the spirit of OoTMM's `er*=full`. Not recommended for adventure, because thematic pairing is part of the fiction.

### In-game connection randomization (all [S1], optional)
- **Aria:** area randomization over the 34 inter-area door records (the AoSR AreaRandom / AreaRandomLite model, reimplemented, not Fuse's code; report 11 §4.1). Boss shuffle over the six dead-end bosses (the Dead-endShuffle model). DoorRandom stays off for adventure (no logic).
- **Fusion:** MARS elevator shuffle (`elevator_connections`) and sector-tube shuffle (`sector_shortcuts`); door-lock rando (`door_locks`).
- All three are off in Grand Tour and on in Saga. Discovering two new worlds and a new castle layout at once is too much for the default.

---

## 5. Item pool and item model

### Locations
- Fusion: 126 (23 majors including bosses, data rooms, security rooms and 3 event consoles; 103 tank minors).
- Aria: 118 (the AoSR location set: room-entity pickups, with 3 converted).
- Total: **244 locations**.
- Optional extras:
  - "Echo rewards" [S1]: one bonus pickup the first time both bosses of an echo pair are dead. 8 pairs give +8.
  - Enemy soul drops stay as a separate shuffle, as in Aria randomizers today.

### What is shuffled
| Class | Contents | Placement |
|---|---|---|
| Samus progression | Missile data, Super/Ice/Diffusion data, Morph Ball, Bomb data, PB data, Charge/Wide/Plasma/Wave/Ice beams, Hi-Jump, Space Jump, Speed Booster, Screw Attack, Varia, Gravity (MARS stacking and split suits on) | Either world, subject to the entwine ratio |
| Soma progression | Malphas, Hippogryph, Skeleton Blaze, Grave Keeper, Kicker Skeleton, Galamoth, Flying Armor, Giant Bat, Black Panther, Undine, Skula, one rush soul (Devil/Curly/Manticore) | Either world, subject to the entwine ratio |
| Shared keys | Keycards L1-L4; Infant Metroids (N placed, M required); 3 Dracula-soul tokens; Ancient Books 1-3 (hints) | Either world, freely |
| Samus minors | 48 Missile, 20 Energy and 32-36 PB tanks | Station by default ("minors stay home"); option "mixed" |
| Soma treasure | Weapons, armour, accessories, consumables, money, non-progression souls (tiered and depth-weighted like AoSR `weight`) | Castle by default; option "mixed" |

**Entwine ratio** (default 40%, options 0/25/40/60/random): the share of each hero's progression placed in the *other* world.
- 0% gives two parallel randomizers connected by doors. That is the fallback preset for players who dislike cross-dependency.
- Above 60%, each world mostly holds the other hero's progression, and it starts to feel like a chore.
- "Minors stay home" keeps the station full of tanks and the castle full of weapons, so each world still looks and plays like itself.

### Dracula-soul tokens (redesigning the Graham gate)
- The seed picks three Dracula souls (one red, one blue, one yellow), as AoSR always does.
- They are placed as *items*, in either world.
- **[S1]** When Soma owns all three, the Graham check passes, whether or not they are equipped. Ownership is checked as a flag. This deliberately relaxes vanilla's equip check, because two of them may have been found by Samus and the "equip three odd souls" puzzle adds nothing on top of a hunt across two worlds. A "Vanilla Graham" option keeps the equip requirement for purists.
- **[S2 free destinies]** Samus satisfies the same flag check by carrying the tokens.
- Ancient Books 1-3 each name the world and area of one token.

### What an item means to each hero
| Item | Samus | Soma |
|---|---|---|
| Her abilities (Space Jump etc.) | Native | Nothing. Found by Soma, delivered to her |
| His souls (Malphas etc.) | Nothing. Found by Samus, delivered to him | Native |
| Keycards L1-L4 | Open station hatches | [S3] Open station hatches |
| Varia Suit | Heat and cold protection | [S3] Heat and cold protection on the station (PYR, ARC); no effect in the castle |
| Gravity Suit | Full water movement | [S3] Water movement on the station (Skula-equivalent for AQA); no effect in the castle |
| E-tank / Missile tank | +100 energy / +5 missiles | Only with "Shared vitality": HP Max Up / MP Max Up |
| Infant Metroid | Shared count toward SA-X | Shared count; Soma can pick them up |
| Dracula-soul token | Carries it ([S2] counts for Graham under free destinies) | Owns it (counts for Graham) |

At S2, Samus in the castle uses only her own kit, with logic rules translating it into castle skills: Space Jump means `fly`/`fly_high`, Hi-Jump/wall jump means `dj`, Morph Ball means `slide` (if Aria slide gaps admit a 15 px ball; unverified, report 00 C3), Gravity means `swim`, and Speed Booster/Screw Attack mean `wtr_rush` (the waterfall). Castle gates she can never pass: Chronomage time-stop and the Graham door (unless free destinies). At S3, Soma uses report 08 §4b's equivalents on the station: slide or bat for morph tunnels, Panther for speed blocks, rush souls for screw blocks, bullet souls for missile blocks, an AoE guardian for PB blocks, and Skula for water. Ladder and ledge-grab rooms are marked Samus-only rather than edited.

### Early-game guarantees [S1]
1. The Arrival pair is open and requirement-free from minute 0.
2. Start world sphere 0 contains one Soma movement soul from {Malphas, Black Panther, Flying Armor} and a starting weapon of RandLowMid tier or better. If Samus starts, Missile data and Morph Ball are reachable in the Main Deck.
3. **First letter rule:** at least one of the *other* hero's first two progression items is in the start world's sphere 0-1, so there is a reason to cross within 20-40 minutes.
4. **Two-world sphere rule:** the generator rejects a seed in which any sphere offers progression in only one world for two consecutive spheres. That one world might be dry, but there is always somewhere else to go.
5. Panther placement follows the community's `panther=FirstAlways` preference as an option. It is default-on in Evening, and default "early" (spheres 0-2) in Grand Tour.

---

## 6. Progression and pacing

### Three acts (Grand Tour targets)
| Act | Time | What opens | Feel |
|---|---|---|---|
| I. Home turf | 0:00-0:45 | Start world sphere 0-1, the Arrival pair, the first echo, the first letter | Each hero learns their kit; the first crossing is a reveal |
| II. The web | 0:45-3:00 | 3-4 more Resonance doors discovered; both worlds open area by area; 6-9 delve-cross cycles | Choosing which frontier to push; portals as shortcuts |
| III. Eclipse | 3:00-4:00 | Go mode: the Eclipse link opens, then both finales | Two climaxes in a row, joined by one door |

### Avoiding stuck stretches
- **Two-world sphere rule** (section 5): when one world dries up, the other has work.
- **Cross-hints.** Fusion's Navigation terminals (11 stations, MARS `navigation_text`) give hints about *castle* items. Ancient Books, Hammer's shop dialogue and a new message shown the first time each Resonance door is crossed ("Something here belongs to the other one: Space Jump, Clock Tower") give hints about *station* items. Each hero spends time helping the other, which is the entanglement made literal. [S1]
- **Counters.** Per-area item counters (AoSR `majctr` and MARS minimap counters), plus a pause-screen "Bond log" listing items sent to the other hero since your last crossing. This is the in-game answer to "SMZ3 needs a tracker." [S1; the Bond log needs a small pause-menu page in each game]
- **Getting home.** Aria telestart (L+Select to the start room) and MARS Warp-to-Start remain. New "Resonance recall" [S1, medium effort]: at any save room you can warp to the save room nearest any discovered Resonance door *in the same world*. Aria's warp-room UI is the natural host; on the Fusion side it is a save-station menu option.
- **Portals near saves**, so a crossing never ends in a long walk.

### Go mode, "the Eclipse"
Go mode arrives when both destinies are unlocked:
- Fusion: the required Infant Metroids are collected (MARS `required_metroid_count`, so SA-X spawns).
- Aria: all three Dracula-soul tokens are owned and the Top Floor is reachable.

This should land about 75-85% of the way through, near 3:00-3:20 in Grand Tour. The Eclipse link then opens (a door flag check), and both finales are about 10 minutes apart through it. If only one destiny is met, that finale is still playable, and its echo makes the other final gate easier (Julius wounds SA-X, and the reverse).

---

## 7. Win conditions and optional goals

**Default: Twin Destinies.** Soma defeats Chaos and Samus defeats the Omega Metroid, in either order. The second kill rolls shared credits.
- Chaos requires the Graham gate (Dracula tokens), then Julius, then the Chaotic Realm (the true-ending path).
- Omega requires N Infant Metroids, then SA-X, then the escape.

| Goal option | Stage | Notes |
|---|---|---|
| Twin Destinies (default) | S1 | Both finals |
| One Destiny | S1 | Either final ends the seed. Short Story uses it |
| Eclipse Hunt | S1 | Collect N "Eclipse shards" (Infant Metroids and Dracula-soul tokens are the same class, placed anywhere), then either final |
| All Echoes | S1 | Kill both bosses of every echo pair, then Twin Destinies |
| Free Destinies | S2 | Samus may take the castle destiny |
| Swapped Destinies | S3 | Soma kills Omega; Samus kills Chaos |

**Optional, not required (adventure trophies):**
- All souls (the Chaos Ring condition, kept from vanilla).
- 100% items in both worlds.
- Every Resonance door discovered.
- Fusion's five IGT/percentage endings, with thresholds rescaled to combined time: under 3 h, 3-5 h, over 5 h; 100% shows the best image. The "your time decides the ending picture" tradition carries over.

---

## 8. Seed length and presets

**Target:** Grand Tour 3.5-4.5 hours for a player who knows both games; 5-6 hours first time. Report 08 estimates 2-4 h for a combined casual seed; the adventure default deliberately sits at the long end.

| Preset | Length | Portals | Entwine | Hunt | Other |
|---|---|---|---|---|---|
| **Short Story** | ~2 h | 4, all known | 25% | 4 of 6 Metroids | One Destiny; no echoes; Shared vitality on |
| **Evening** (raceable) | 2.5-3 h | 5 (Arrival + 4) | 40% | 6 of 8 | Twin Destinies; Panther FirstAlways; Casual EXP; hints on |
| **Grand Tour** (default) | 3.5-4.5 h | 6 (Arrival + 4 discovered + Eclipse) | 40% | 8 of 12 | Echoes at 75%; cross-hints; Resonance recall |
| **Saga** | 6-8 h | 9 incl. Restricted | 60% | 12 of 20 | Aria area rando, Fusion elevator/tube shuffle, door-lock rando, boss shuffle, All Echoes, minors mixed |
| **Kindred** [S2] | 4-5 h | 6 | 40% | 8 of 12 | Samus visits the castle; save-room tag; late-flight rule |
| **Entwined** [S3] | 5-6 h | 6 | 50% | 10 of 15 | Both visit; Swapped Destinies available |

**Options, grouped:**
- **World:** start world (castle / station / random); Resonance count (2-9); Resonance shuffle (thematic / random / full); visibility (discover / known / hidden).
- **Items:** entwine ratio; minors home or mixed; shared vitality; Vanilla Graham; Panther placement; starting gear tiers (AoSR vocabulary).
- **Goals:** goal; Metroids placed and required; echo strength (off / 75% / 50%) and echo rewards.
- **In-world rando:** Aria area/boss shuffle; Fusion elevator, tube and door-lock shuffle; enemy rando *within each game only* (Fuse-style ID windows in Aria; MARS's unwired `random_enemies.py` in Fusion). There is deliberately no cross-game enemy option.
- **Difficulty:** EXP curve (AoSR `levelexp`); Fusion trick tiers (Randovania categories); Aria logic tiers; environmental damage (MARS).
- **Characters** [S2+]: visiting allowed; tag at save rooms; destinies (bound / free / swapped).
- **QoL:** Bond log, Resonance recall, cross-hints, map assist.

---

## 9. Delivery stages

### Stage 1: natives only
**Needs:**
- Portal transitions with an SRAM handoff and autosave (core tech).
- Cross-game pickups: a new Aria item type plus MARS `Upgrade_*` IDs, with icons and messages.
- One save holding both games.
- A combined generator with per-world logic (Randovania Fusion DB plus our own Aria graph).
- Shared counters (Metroids and Dracula tokens) readable by both games.
- Graham flag check; Eclipse door flag.
- Echo HP scaling at boss spawn (one flag read per boss).
- Cross-hint text (MARS navigation text; Aria book and Hammer strings).
- Discovered-portal pins on both maps.
- Stretch goals: Bond log page, Resonance recall.

**What is fun already:** the delve-stall-cross loop, finding each other's powers, discovering doors, echo bosses, hints across worlds, and two finales joined by the Eclipse. This alone is a complete adventure randomizer, comparable in scope to SMZ3 and with more identity.

### Stage 2: Samus can visit the castle
**Needs:**
- Samus player object in Aria (the Julius-slot route, report 04 §5).
- Samus-in-castle logic rules (the skill translation in section 5).
- The Relay rule with hold-L override; save-room tag.
- Damage rescaling for Samus versus Aria enemies.
- Graham door character check.
- **Late-flight rule:** the generator keeps Space Jump and Screw Attack out of spheres 0-2 when visiting is on, so Samus does not flatten the castle early (report 08: Space Jump trivialises every vertical gate).

**What it adds:**
- Build variety: "Do I push the Clock Tower with Soma's Hippogryph, or bring Samus through Frozen Time and Space Jump it?"
- Earlier access to castle checks via her kit.
- Soma remains the specialist for Chronomage, the waterfall (until Speed/Screw) and Graham.

### Stage 3: Soma can visit the station
**Needs:**
- Soma player object in Fusion (the hardest piece; ship a soul subset, report 00 §5.8).
- Soma-on-station logic: the report 08 §4b equivalents, with ladder and ledge-grab rooms marked Samus-only.
- Keycard, Varia and Gravity meanings for Soma.
- Save-station tag.
- Swapped Destinies.
- Stretch: X parasites dropping a small set of souls.

**What it adds:** full symmetry, the Swapped Destinies goal, and the Entwined preset.

### If stage 3 never ships
The design still holds together. With Soma as the homebody and Samus as the traveller, the asymmetry becomes characterisation: Samus is the bounty hunter who goes anywhere, and Soma is bound to Dracula's castle by his own blood. Kindred (S2) becomes the flagship preset; Swapped Destinies is the only goal lost. Nothing in the S1/S2 loop depends on S3.

---

## 10. Failure modes and counters

| Failure mode | Where it comes from | Counter |
|---|---|---|
| "Two randomizers taking turns" (no felt entanglement) | Pure native relay at S1 | Entwine ratio (each world holds the other's power); echo bosses; cross-hints that make each hero the other's scout; Dracula tokens spread across both worlds; the Eclipse link as a shared climax |
| Tracker fatigue ("very draining", SMZ3) | Two inventories, two maps | Bond log; per-area counters; discovered pins on both maps; hints in world; "minors stay home" so each world's pickups mostly mean that world |
| Early stuck stretch (SMZ3's swords-in-SM problem) | Shuffled gates across worlds | Arrival open at 0:00; sphere-0 movement soul and Missiles/Morph; first letter rule; two-world sphere rule |
| Backtracking slog in a long seed | 244 locations, two maps | Portals within 2 rooms of saves; Resonance recall; telestart and Warp-to-Start; portals placed as shortcuts |
| Death undoes cross-world progress | Warm-reboot reload | Crossing a portal autosaves both games (the handoff writes SRAM anyway); portal rooms are next to saves; dying reloads the last save or crossing |
| Points of no return | Fusion Navigation-after-Ridley, the escape timer; Aria's bad ending, Chaotic Realm | MARS removes the Navigation lock and has open escape. Portals are disabled during the escape. Graham's door does not open without the tokens, so no bad-ending fight is possible. The Chaotic Realm is entered only for the finale. |
| Samus flattens the castle [S2] | Space Jump, Screw Attack | Late-flight rule; castle-only gates (Chronomage, Graham door); Samus-castle logic modelled per character |
| Soma crawls through Fusion's long corridors [S3] | Walk speed 1.5 vs 3.0 px/f | Panther early when visiting is on; ladder and ledge rooms Samus-only |
| Level imbalance | Soma levels only in castle time; Samus has no levels | Casual EXP by default; echo bosses rebalance; Shared vitality option |
| Combat mismatch [S2/S3] | ~10x HP and damage scale | Per-character damage scaling at the boundary (outside this loop design; required by the frame) |
| Hint text spoils discovery | Over-specific hints | Hints name an area, not a room; portal messages name one item per crossing; "Hidden" visibility option for purists |
| Seed too long for one sitting | Adventure length | Single save, autosave at portals, Short Story and Evening presets |

---

## 11. Why this is fun

- You get to play two of the best GBA explorers as themselves, with nothing watered down. Each one is also the other's best friend without either knowing it.
- Picking up something that is not yours is exciting. "SPACE JUMP - sent to Samus" turns a dead end in the castle into an itch you need to scratch on the station.
- Doors are mysterious again. Any door might be the one that drops you into the other game.
- Killing Ridley-X makes Balore easier, so your victories carry over between worlds.
- Each world's hint-givers point at the other, so you are always scouting for someone.
- The ending is two final battles in a row, joined by one door between Dracula's throne and the SA-X.
- It is long by design, saves at every crossing, and has presets for an evening or a weekend.
- Every stage adds a real new decision (who goes where) without breaking what came before.

---

## Open items for the orchestrator and lead
- Verify each candidate door's index and lock state (Randovania DB, cvaos `entrance_info.csv`, current MARS room edits) and its distance to a save room.
- Confirm that a boss-spawn HP write is cheap in both engines for echoes (Fusion `sPrimarySpriteStats` override at spawn; Aria enemy record HP at `+12`, or the entity at spawn).
- Lead's call: whether owning the three Dracula tokens without equipping them is acceptable to the Aria community for the default (Vanilla Graham remains an option).
- Rescale Fusion's ending-time thresholds against measured Grand Tour playtests.
