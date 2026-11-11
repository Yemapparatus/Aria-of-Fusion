# Two Hearts: a gameplay loop that is fun at every delivery stage

Design proposal, bootstrap phase, 2026-11-10. Lens: **fun at every stage**. The proposal works at stage 1 (natives only), gets better at stage 2 (Samus can visit the castle) and better again at stage 3 (Soma can visit the station). Every mechanic is tagged with the stage it needs: **[S1]**, **[S2]** or **[S3]**.

Inputs: research reports 00, 02, 04, 05, 08 and 11 in `docs/research/`. Room and door names marked *(candidate)* still have to be checked against map data: the cvaos/Fuse door tables for Aria and Randovania's Fusion dock list for the station.

---

## 1. Pitch and audience

**Pitch.** Two worlds, two heroes, two final bosses, one save. The BSL station and Dracula's castle are joined by six named portal doors. Each world hides the other hero's keys: Soma's Malphas soul sits in a Sector 2 tank block, and Samus's Speed Booster is the soul statue reward after Big Golem. The seed ends when both "hearts" are destroyed: **Chaos**, the castle's heart, and the **Omega Metroid**, the station's. Graham's door opens on objectives that include Fusion bosses, and the SA-X hunt counts Infant Metroids carried by Aria bosses, so neither game can be finished on its own. At stage 1 this is a tight, readable SMZ3-style crossover using each game's native randomizer feel. At stage 2 Samus can walk into the castle, and every portal becomes a choice: *who steps through?* At stage 3 both heroes go anywhere, and the hour-to-hour game becomes picking the right hero for each region.

**Who it is for, in priority order.**
1. **The Aria randomizer racing community** (racetime `aosr`, over 1,200 races, glitchless). They know Panther-first, AreaRandom, Dead-endShuffle and Graham objectives. The default preset reads like their own settings with a second world attached, and a Sprint preset fits close to their roughly one-hour race habit.
2. **Fusion randomizer players** (MARS, Randovania, Archipelago). They get an open-world Fusion with the Infant Metroid hunt and SA-X go mode they already know.
3. **Casual fans of both games** who want a 2 to 4 hour crossover with a tracker built in, not a spreadsheet.
4. **Couch pairs.** At stage 1, the world decides the hero, so two people can hand the console over at every portal (the "Relay" way to play, section 8). This costs no engineering.

---

## 2. The loop

### 2.1 Minute to minute

Minute to minute, each world plays like its own randomizer, and that is deliberate:
- **In the castle (Soma):** Aria randomizer play. Clear a room, check the soul statue or candle, take the soul compass ping, decide whether to farm a soul or push on, level up, buy from Hammer.
- **On the station (Samus):** Fusion randomizer play. Read the minimap for tank blocks, bomb-check walls, plan around security hatches, check what each Navigation-room hint says.

The crossover adds **one new minute-to-minute decision: "Do I cross now?"** Every portal shows on both pause maps with an icon and, on the Fusion side, its lock colour. Pickups for the absent hero say so ("MALPHAS - Soma's soul" on the station, "SPEED BOOSTER - for Samus" in the castle), so every pickup visibly changes what the *other* world offers.

### 2.2 Hour to hour

Hour to hour, the seed is a **web of portals that opens in waves**:
- **Wave 1 (0 to 20 minutes): the Front Door.** Castle Corridor and the Main Deck are joined by an always-open portal. Both worlds give a first handful of checks, and the generator guarantees that the first crossing pays off (section 6).
- **Wave 2 (20 to 70 minutes): the web.** Movement and keycards open the themed portals: Reservoir to Sector 4 AQA, Floating Garden to Sector 2 TRO, and so on. Each one is a **logic shortcut**, in the SMZ3 sense. Sector 4 can be reached through the Reservoir long before the Main Deck elevator route is open, and the Floating Garden can be reached from TRO without Undine or Hippogryph.
- **Wave 3 (70 minutes on): the two hearts.** Graham's objectives and the Infant Metroid count fill up across both worlds. Go mode is visible on both pause screens. The player picks a finale order, beats one heart, and the **Finale Link** carries them straight to the other.

At **stage 2** the hour-to-hour layer gains a decision: which hero takes the castle region in front of you. At **stage 3** that decision covers both worlds.

### 2.3 Narrated example seed (stage 1, "Crossing" default preset)

Settings: 6 fixed portals, Panther FirstAlways, Morph Early, 10 Infant Metroids placed and 6 required, Graham's Writ = 3 Dracula souls + 2 boss objectives, within-game enemy rando ±20, Aria Dead-endShuffle. Times are for a strong racer.

- **0:00** Name entry, Castle Corridor. Starting red soul: Skeleton. A soul statue east of the start gives **Black Panther** (Panther first). The pause map shows the Front Door portal two rooms east of the first save room. Graham's Writ, read from the Ancient Book screen: *Flame Demon, Giant Bat, Succubus; defeat Death; defeat Nettori-X*. So Graham needs a Fusion boss.
- **0:04** Creaking Skull. The Castle Corridor checks give a Missile Tank (Samus's, shown as a Fusion tank sprite) and the **Main Missile Data** (for Samus). No Soma mobility yet beyond Panther. The castle is gated by double jump, so it's time to cross.
- **0:09** Through the Front Door. The screen fades for about a second, and Samus stands in a Main Deck room next to the Sector Hub *(candidate)*, with missiles. **Morph Ball** is in the Quarantine Bay (Morph Early guarantee). Arachnus is beaten and gives **Infant Metroid 1/6**. A Main Deck tank block holds **Malphas**: "MALPHAS - Soma's soul".
- **0:18** A Navigation-room hint: "*Chapel hides the L1 keycard.*" That is a castle hint shown on the station. Back through the Front Door.
- **0:20** Soma now has Malphas. Chapel: Manticore, then the **L1 keycard** (a Fusion item found in the castle) and **Flame Demon**, the first Dracula soul (a placed item here, not its vanilla Forbidden Area drop). **Skula** comes from the Chapel's soul statue.
- **0:31** The Study opens with Malphas. Great Armor holds **Hi-Jump** (for Samus). The Inner Quarters, with Panther + Malphas, give **Infant Metroid 2/6**. That one is on Headhunter, because Aria bosses can carry Metroid tokens.
- **0:40** With Skula, Soma enters the Underground Reservoir and finds the **Waterworks portal** to Sector 4 AQA. Its Fusion-side hatch is L1, which is already owned. Cross.
- **0:42** Samus arrives in Sector 4 without ever taking the AQA elevator. Serris holds **Undine** (Soma's soul, a cross-game boss reward). Two tanks are on the way. The Sector 4 Navigation room hints that Giant Bat (a Dracula soul) is in Sector 2. Back through the Waterworks.
- **0:55** Undine in the castle opens the Floating Garden. Julius's room is still sealed. The Garden's **Greenhouse portal** (to Sector 2 TRO) is reached from the castle side. Cross. Zazabi drops **Bombs**, the Nettori-X fight is objective 2 for Graham, and **Giant Bat** is in a tank block.
- **1:12** The middle game. Six portals are reachable, and the player bounces between Clock Tower and Sector 3 PYR through the **Boiler portal** to collect Varia (station heat) and Hippogryph (castle). Death is beaten: objective 1. Infant Metroids are now 5/6.
- **1:28** A Sector 6 tank block holds **Succubus**, the last Dracula soul. Soma's side is now in go mode: Graham's Writ is complete. The sixth Metroid is still missing.
- **1:34** Balore in the Arena carries **Infant Metroid 6/6**. Both pause screens show "GO MODE". The player picks the castle first: Top Floor, Graham with the three souls equipped (vanilla equip check, because Soma is native), then Julius, then the Chaotic Realm.
- **1:52** Chaos falls. No credits yet: the **Finale Link** fades to the Operations Deck, and Samus is at full energy outside the SA-X room.
- **1:55** SA-X, then the escape countdown from the Docking Bay Hangar (MARS open escape), then the Omega Metroid, then the Ice Beam via the SA-X core, then the win.
- **2:03** Combined credits, with both final times and the portal-crossing count.

### 2.4 The same seed at stage 2 (what changes)

The castle is the same, but every station-to-castle crossing asks **"Samus or Soma?"**
- At 0:31, Hi-Jump is found in the Study. The player crosses back from the station **as Samus** and climbs the Clock Tower shaft with Hi-Jump + wall jumps. That reaches Death's area 15 minutes earlier, but Samus cannot absorb souls, so Death's kill gives the objective and no soul.
- At 0:40, Samus has no Gravity Suit, so the Reservoir is a Soma job. The player swaps at the Reservoir-side save statue.
- The seed runs about 10 to 15% shorter, and the route has real hero decisions in it.

---

## 3. Character rules

### 3.1 Who plays where, per stage

| Stage | Castle | Station | How the hero is chosen |
|---|---|---|---|
| S1 | Soma only | Samus only | The world decides. Crossing a portal always gives you the native hero. |
| S2 | Soma **or** Samus | Samus only | **Portal choice:** station to castle shows a two-option prompt during the fade. **Castle save swap:** at any castle save statue, hold Select + L (or a menu entry) to switch heroes. Castle to station always gives Samus. |
| S3 | Soma or Samus | Samus or Soma | Portal choice both ways, plus save swap in both worlds (Fusion save stations and Navigation rooms). |
| S3+ (option) | either | either | **Free tag:** switch anywhere on a cooldown. This is the expensive variant, an option only, never a default. |

**Why portal choice and save swap.** Both happen where the engine already reloads a room: a game switch at a portal, a save room at a statue. That is the cheap place to swap the player object. The choice is made during the fade, so it costs the player nothing.

### 3.2 Home Finales (default rule, all stages)

- **Graham, Julius and Chaos must be fought by Soma. SA-X and the Omega Metroid must be fought by Samus.**
- The door to Graham's room and the Operations Deck hatch to SA-X are "home doors". A visiting hero gets a text box ("Only Soma may face Graham") and is pushed back one tile. The save statue or station next to them allows a swap.
- Why:
  1. It keeps each hero essential to the end.
  2. It keeps Aria's true-ending soul-equip check working unchanged, because Soma is always the one who meets Graham.
  3. It avoids porting the scripted Omega sequence (forced 1 HP, Ice Beam via the SA-X core) to Soma.
- Option `finales=open` (S2/S3) drops the rule for players who want Samus vs Chaos. It needs a flag-based Graham check ("souls collected" instead of "souls equipped").

### 3.3 Visiting bosses

- **S2, Samus vs Aria bosses:** allowed by default. Aria bosses have plain HP and elemental weaknesses, which can be rescaled.
- **S3, Soma vs Fusion bosses:** allowed only for Arachnus-X, Serris-X, Yakuza-X, Nettori-X and Ridley-X. The research tables give these HP plus weakness flags.
- **Native-only bosses** (scripted or flagless): Zazabi-X, B.O.X. and B.O.X. 2, Nightmare-X, the Core-X fights, SA-X and Omega.
- Option `visitorbosses=native|allowed|all`.

### 3.4 What each hero keeps, and what is shared

| | Kept per hero | Shared by both |
|---|---|---|
| Health | Samus: energy and E-tanks. Soma: HP/MP from level and HP/MP Max Ups. | (option `sharedvitality`: each E-tank also gives Soma +HP, each HP Max Up gives Samus +energy) |
| Offence | Samus: beams, missiles and PBs with ammo. Soma: weapons, souls, equipment and stats. | none |
| Progress | none | location flags (a check taken by either hero is gone), boss kills, keycards (global security levels), Infant Metroid count, Graham objectives, both maps' explored cells, portal unlocks |
| Growth | Soma: EXP and level. **S2 default: EXP from Samus's kills in the castle goes to Soma**, so a Samus-heavy route does not leave Soma under-levelled for the Home Finale. | gold (Soma spends it, but either hero picks it up) |
| Souls | Only **Soma** gets souls from enemy kills. Samus kills never drop souls. **Soul pickups** (statues and placed souls) found by Samus go to Soma's inventory. | |

---

## 4. World connection

### 4.1 Default: six fixed, two-way, themed portal pairs, plus the Finale Link

| # | Name | Castle side *(candidate door)* | Station side *(candidate hatch)* | Default Fusion-side lock | Why this pairing |
|---|---|---|---|---|---|
| P1 | **Front Door** | Castle Corridor, a door one room from the first save room east of the start | Main Deck, a hatch near the Sector Hub / Concourse save station | open (L0) | Both starting regions. Guarantees an early crossing. |
| P2 | **Quarters** | Inner Quarters, near its save room | Habitation Deck | random L1-L2 | Living quarters to living quarters |
| P3 | **Waterworks** | Underground Reservoir, upper section beside the save room | Sector 4 AQA, the Navigation-room hatch | random L1-L3 | Water to water. Skula/Undine on one side, Gravity on the other. |
| P4 | **Greenhouse** | Floating Garden | Sector 2 TRO, the Navigation-room hatch | random L1-L3 | Garden to jungle |
| P5 | **Boiler** | Clock Tower, mid-height | Sector 3 PYR, the Navigation-room hatch | random L2-L4 | Gears to boilers. Heat (Varia) sits behind the portal. |
| P6 | **Proving Ground** | The Arena, near the Arena save room | Sector 1 SRX, the Navigation-room hatch | random L2-L4 | Monster arena to SR388 wilderness |
| F | **Finale Link** | Chaotic Realm exit / Top Floor save room | Operations Deck, outside the SA-X room | opens only after the first heart dies | Carries the player to the second finale with no backtracking |

Options `portals=8` add **P7 Crypt** (Underground Cemetery to Sector 5 ARC: Legion's crypt to Nightmare's frozen sector) and **P8 Nave** (Chapel to Sector 6 NOC).

**Placement rules for every portal door:**
1. Each portal is an ordinary existing door. Both its rooms are enemy-free and at most one room from a save point. The portal is also an autosave point (4.3), so the player must never be autosaved into a fight.
2. On the station side, prefer the left or right hatches of the 11 Navigation rooms. They are already special rooms, sit near each sector's elevator, and MARS turns them into hint terminals. The hint and the portal then sit side by side.
3. A Fusion-side hatch can be locked with MARS's existing `door_locks` levels (L0-L4). This is **free cross-game gating**: a castle player sees "Waterworks: GREEN" on the pause map and knows a Fusion keycard is needed. The castle side of a portal has no lock. Aria doors have no colours, and the lock only matters from the station side. So **every portal is two-way once open, and one-way (castle to station blocked) until its keycard is found**. A one-way portal that you can enter but not leave is never generated.
4. A portal never replaces a vanilla door that is the only route into an area. The door it replaces is re-routed in logic like any other area connection.

### 4.2 Randomization options (in order of engineering cost)

| Option | What it does | Stage | Notes |
|---|---|---|---|
| `portals=fixed` (default) | Table above | S1 | Learnable. Racers memorise six links in one seed. |
| `portals=shuffled` | The six castle sides and six station sides are drawn from a whitelist of about 20 candidate doors per world that meet rule 1, then paired at random | S1 | Generator only, plus a longer candidate table |
| `portallocks=random/none/vanilla` | Fusion-side hatch levels | S1 | MARS `door_locks` |
| `area=AreaRandom` (castle) | Fuse-style area-door shuffle, rebuilt in our own Aria randomizer (Fuse is closed source) | S1 | The community already loves it. 34 area door records. Uses Fuse's known geometry fixes (Undine statue, Arena platform). |
| `elevators=Sectors/All`, `tubes=on` (station) | MARS elevator and sector-tube shuffle | S1 | Already in the MARS schema |
| `entrances=mixed` | Aria area doors, Fusion sector tubes and portal endpoints in **one** pool. A castle area door may lead into Sector 5. | S1 (late) | OoTMM's `full` scope. High logic complexity. Expert option only. |

Fusion room-to-room door rando is not offered. MARS has not exposed it yet, and the lens asks for little new engine work.

### 4.3 Transition, save and death semantics [S1]

- A portal crossing writes the handoff record to SRAM. That is required by the warm-reboot design (report 00, finding 3), and it **is** an autosave.
- Death in either world reloads the most recent save statue, save station or portal crossing, in whichever world it was.
- Warp-to-start exists in both worlds: MARS's pause-menu warp and Fuse-style `telestart` (L + Select). A **Recall** option (warp to the last portal crossed) is one cheap extra entry.

---

## 5. Item pool and item model

### 5.1 What is shuffled

| Pool | Content | Count (approx.) |
|---|---|---|
| Fusion majors | Charge, Wide, Plasma, Wave, Ice; Missile Data, Super, Ice, Diffusion; Morph, Bombs, PB Data; Hi-Jump, Speed Booster, Space Jump, Screw; Varia, Gravity; Keycards L1-L4 | 22, using MARS stacking for beams, missiles and suits |
| Fusion minors | 48 Missile, 20 Energy, 36 PB tanks (AP default) | about 104 |
| Aria progression | the 18 Fuse tokens: Gravekeeper, Skeleton Blaze, Malphas, Kicker, Hippogryph, Galamoth, Flying Armor, Giant Bat, Black Panther, Undine, Skula, one rush soul, Ancient Books 1-3, Dracula souls 1-3 | 18 |
| Aria treasure | weapons, armor, consumables, money and decoy souls, tiered and depth-weighted (Fuse `weight=2.5` model) | about 100 |
| Goal tokens | Infant Metroids (default 10 placed) | 10 |
| Locations | Fusion 126 (23 majors + 103 tank blocks), Aria 118, **plus 10 Aria boss-kill checks** (Creaking Skull, Manticore, Great Armor, Big Golem, Headhunter, Death, Legion, Balore, plus Julius and Graham only under `bosschecks=all`) | about 252 |

Enemy soul drops stay a separate system, as in Fuse: they are shuffled within the castle and are never progression. Hammer's shop stays castle-only by default.

### 5.2 Cross-game placement rules

1. **Progression crosses; filler mostly stays home.** Any progression item may land in either world. Option `crossover=low/normal/high` targets roughly 20 / 35 / 50% of each hero's progression in the *other* world. Fusion tanks and Aria treasure stay in their own world by default (`fillermix=off`). A potion in a Fusion tank block is a disappointment, and leaving filler at home keeps each world's own reward feel. With `fillermix=on`, Fusion tanks can sit on castle pedestals and the reverse.
2. **Keycards are weighted toward the castle** at `crossover=normal`, because portal locks are their second job. Finding L3 in the Study and knowing it opens the Boiler portal is the most "two-games-one-world" moment the design has.
3. **Aria boss-kill checks** may hold any progression or an Infant Metroid. At least 3 Infant Metroids are placed in the castle at `normal`. In-world flavour: Chaos's power has taken in X parasites, and Aria bosses carry their cores.
4. **Graham's Writ** (Graham's true-ending gate, Fuse's `SoulBossObjectives` widened): the 3 Dracula souls, which are placed items in either world and must still be **equipped** at Graham (vanilla check, since Soma is the Home-Finale hero), plus **K boss objectives drawn from both worlds** (default K=2, at least one Fusion boss).

### 5.3 What an item means to each hero

| Item | Stage 1 | Stage 2 adds | Stage 3 adds |
|---|---|---|---|
| Fusion movement (Hi-Jump, Space Jump, Speed Booster, Screw, Morph) | Samus's, on the station | **Also Samus's keys in the castle**: Space Jump = flight, Morph = slide gaps, Speed/Screw = waterfall rush, Hi-Jump + wall jump = most `malphas` ledges | none |
| Gravity Suit | Samus's water and lava | Castle water for Samus (Aria's `skula` gates) | **Shared:** lets Soma survive station lava |
| Varia Suit | Samus's heat and cold | none | **Shared:** heat/cold protection for Soma on the station |
| Keycards L1-L4 | Station hatches **and** portal locks | none | Global for both heroes |
| Missile / PB data and tanks | Samus's | Fusion-typed breakables in the castle, where the castle side maps them to Aria breakable walls | none |
| Aria movement souls | Soma's, in the castle | none (Samus cannot use souls) | **Station keys for Soma**: Skeleton Blaze or Giant Bat for morph tunnels, Black Panther or rush souls for speed-boost blocks, a rush soul or Kicker for screw blocks, Hippogryph for shinespark heights, Skula for flooded rooms |
| Galamoth | Soma ignores Chronomage's time stop | **Flag-based:** whichever hero is in the room ignores it | none |
| Ancient Books | Aria hints | Fusion-side hints too (section 6) | none |
| Infant Metroids | Global token | none | none |
| Echo pairs (option) | One pickup grants **both** halves of a pair: Morph Ball and Skeleton Blaze, Hi-Jump and Malphas, Speed Booster and Black Panther, Screw Attack and a rush soul, Gravity Suit and Skula, Space Jump and Giant Bat | Same | At S3 the pairs are exactly the gate equivalences Soma needs on the station |

### 5.4 Early-game guarantees [S1]

- **Panther first** (community default `panther=FirstAlways`).
- **Morph Early:** Morph Ball and Main Missile Data are reachable from the Main Deck with nothing else. This is SMZ3's fix for the "Morph locked in a Zelda dungeon" complaint.
- **First Crossing pays:** at least 2 progression items for the castle hero are reachable on the station side of the Front Door in sphere 1, and the reverse.
- **No dead start:** sphere 1 holds at least 5 progression items across both worlds, and at least 2 of them open a new portal or a new area.
- **Start world** option: castle (default, matching Aria's name-entry timing), station, or random.

---

## 6. Progression and pacing

**How the seed opens up.** Three gate families interlock, and each family belongs mostly to one world:
- **Castle movement** (souls) opens Aria areas.
- **Station weapons and suits** open sectors and Fusion breakables.
- **Keycards** open station hatches *and* portals.

Because portals are shortcuts, a keycard found in the castle can open a whole sector from the "wrong" side. That is where the seed's surprises come from, and it reduces how much the Main Deck elevator hub is used in a seed.

**How stuck stretches are avoided:**
1. **Sphere-width floor (generator).** In every logical sphere, reject a seed if the newly reachable locations number fewer than 4, or if all of them are in one world behind a portal the player cannot yet open.
2. **Portal visibility.** Every portal, open or locked, is drawn on both pause maps from the start with its lock colour. Players never wonder whether a link exists. They know what it needs.
3. **Cross-world hints, the main anti-stuck tool, all S1:**
   - The **Fusion Navigation rooms** (11 terminals, MARS `navigation_text`) give hints about **castle** items and Graham's Writ.
   - The **Aria Ancient Books** and Hammer's dialogue give hints about **station** items and Metroid locations.
   - So when you are stuck in one world, the hint is in the other. That makes crossing a reward, not a chore.
4. **Compasses.** Fuse-style soul compass (`majctr`) in the castle, and a "progress item" ping on the station minimap (MARS hint terminals can already mark map cells).
5. **Built-in tracker [S1].** One pause-screen page in both worlds lists the other hero's inventory, the Metroid count, Graham's Writ with ticks, and the portal table. This is the direct answer to SMZ3's "a tracker is virtually required".
6. **Recall.** Warp to the last portal crossed (option, on by default in casual presets).

**When go mode arrives.** Go mode = Graham's Writ complete **and** the required Infant Metroids collected. Both pause screens show it, and MARS already has a Go Mode state for SA-X spawning. Target: go mode at about 75% of expected seed time. The generator estimates it from location depth (Fuse-style depth weighting, applied to both worlds) and re-rolls seeds that would reach go mode before 60% or after 90%. After go mode the **Finale Link** removes the walk between hearts. The two finales together take about 10% of the seed.

---

## 7. Win conditions and optional goals

| Goal | Rule | Stage |
|---|---|---|
| **Two Hearts** (default) | Defeat Chaos (after Graham with the Writ, then Julius, as CVR requires) **and** the Omega Metroid, in either order. Credits after the second. | S1 |
| One Heart | Defeat either final. Fewer Metroids (4/6) and a shorter Writ. Good for a short race. | S1 |
| Relic Hunt | Collect N of M tokens across both worlds (Metroids and Dracula souls count together, e.g. 12 of 18). Then either heart ends the seed. | S1 |
| Gauntlet | Every boss in both worlds, then both hearts | S1 |
| All Souls | Community goal kept as an option; long | S1 |
| Open Finales | Any hero may fight any final. Graham checks "souls collected" | S2 (Samus vs Chaos), S3 (Soma vs Omega) |

**Optional side goals** (shown on the tracker, not required): 100% items in each world; "Hero Swap" count (S2/S3); fastest Front-Door-to-go-mode split. The Fusion IGT endings and the Aria ending quality are both shown on the combined credits.

---

## 8. Seed length targets and presets

| Preset | For | Settings | Racer target | Casual |
|---|---|---|---|---|
| **Sprint** | Weekly races; Aria rando racers | 4 portals (P1, P3, P4, P5), Echo pairs on, **Quiet regions**: 2 Fusion sectors and 3 Aria areas get only filler and are named on the start screen (generator only), 4/6 Metroids, Writ = 3 souls, start with Panther, Morph and Missiles | 60-80 min | 2-2.5 h |
| **Crossing** (default) | The flagship | Table in 2.3 | 1:45-2:15 | 3-4 h |
| **Tour** | Casual, first-time | Crossing + Recall, compasses, hints on every terminal, `logic=easy`, `sharedvitality` on, casual EXP | 2:15-2:45 | 3.5-4.5 h |
| **Labyrinth** | Veterans | 8 shuffled portals, Aria AreaRandom, Fusion elevators and tubes shuffled, `crossover=high`, enemy rando | 2:30-3:30 | 5 h+ |
| **Relay** (how-to-play, not a preset) | Couch co-op at S1 | Any preset. Pass the console at every portal; each player owns one hero. | n/a | n/a |

Stage effect: at S2 the same presets run about 10-15% shorter, because Samus routes through castle regions faster. Presets re-tune Metroid counts per stage to hold the targets.

**Main options** (grouped like Fuse's share-link keys, so the lead's website can host them):
- **World:** `portals` (4/6/8, fixed/shuffled), `portallocks`, `area`, `elevators`, `tubes`, `entrances`.
- **Items:** `crossover`, `fillermix`, `echopairs`, `sharedvitality`, `metroids placed/required`, `bosschecks`, `quiet`.
- **Goal:** `goal`, `writ` (souls / bosses / mixed, K), `finales`, `visitorbosses`.
- **Guarantees:** `panther`, `morph`, `startworld`, `startkit`.
- **Logic:** Aria tiers (AreaTechTiers-style easy/normal/hard), Fusion trick levels (the Randovania categories: wall jump, shinespark, damage runs …).
- **Enemies:** `enemy=RandomPMnn` (castle), Fusion spriteset shuffle (MARS's unwired `random_enemies.py`), never cross-game.
- **QoL and cosmetic:** `telestart`, `recall`, `mapassist`, compasses, palettes, music.

---

## 9. What each delivery stage needs, and what survives without stage 3

### Stage 1: natives only (the whole design is playable)

**Needed:**
- The portal transition with SRAM handoff and a combined save.
- A cross-game item grant both ways:
  - Fusion side: new `Upgrade_*` IDs in MARS's `ObtainUpgrade` plus soul and Aria-item sprites in `major-tanks.gfx`.
  - Aria side: a new pickup type (type 9) hooked in the pickup path, with Fusion item icons.
- Foreign-item text boxes.
- A shared progress block read on each game's boot: keycards, Metroid count, boss flags, Writ state.
- Graham's check widened to Fusion boss flags.
- Aria boss-kill checks: a hook on the boss-defeated flags at `0x0200037E`.
- Navigation text and Ancient Book hint strings, both of which are just text writes.
- The Finale Link: a warp in place of the first credits trigger.
- The pause-screen tracker page in both games.
- A union logic: a new Aria graph using Fuse's *model*, plus Randovania's Fusion DB, with portals as edges.

**Not needed:** combat rescaling, room edits for foreign movesets, character-dependent logic.

**Fun at S1, and why it is enough to ship:** it is SMZ3's proven loop with three improvements SMZ3 lacks:
- Themed portals whose keycard locks are visible from the other world.
- Cross-world hints that turn crossing into a reward.
- Finales that depend on each other (the Writ needs Fusion bosses, and Aria bosses carry Metroids) and are chained by the Finale Link.

### Stage 2: Samus visits the castle (adds the hero decision)

**Needed:**
- The Samus player object in Aria.
- The portal-choice prompt and the castle save-statue swap.
- A Samus skill table for the castle logic. This is Fuse's items-to-skills layer with a second rule set: Space Jump gives `fly`/`fly_high`, Morph gives `slide`, Speed or Screw gives `wtr_rush`, Gravity gives `swim`/`wtr_high`, Hi-Jump + wall jump gives `dj`-class ledges.
- Damage rescaling for Samus against Aria enemies.
- EXP from Samus kills routed to Soma.
- The Galamoth flag for Chronomage.
- The waterfall object accepting Speed Booster or Screw Attack.
- Home doors at Graham.

**Adds:**
- "Samus or Soma?" at every castle entry.
- Samus as the fast scout and Soma as the soul hunter and Home-Finale hero.
- Fusion items becoming two-world keys, which the generator weights later.
- Shorter seeds.

### Stage 3: Soma visits the station (adds full symmetry)

**Needed:**
- The Soma player object in Fusion, with a soul subset (the movement souls above plus a handful of bullet, guardian and enchant souls).
- Mapping Soma's attack classes to Fusion weakness flags: melee to beam, bullet souls to missile, high-MP bullets to super, AoE guardians to power bomb, Panther or rush to speed/screw, ice souls to freeze.
- Morph tunnels accepting slide or bat.
- **Samus-only tags** in logic for ladder and ledge-grab rooms, instead of room edits. Rooms are edited only where a portal or a required route would otherwise be blocked.
- EXP from Fusion enemies.
- Varia and Gravity shared.
- Native-only Fusion bosses.
- Save-station swap.

**Adds:**
- The hour-to-hour "right hero for this region" puzzle in both worlds.
- Echo pairs becoming real equivalences.
- Optional Free Tag.

### If stage 3 never ships

Stage 2 is a complete game. The asymmetry becomes a feature: **the castle is the "two-hero" world and the station is Samus's home ground.** Every station visit is a commitment, so crossing back to the castle (and choosing who enters) stays meaningful. Nothing in the default presets depends on stage 3:
- Home Finales already keep Soma off the SA-X and Omega fights.
- Echo pairs work at S1.
- Shared Varia and Gravity only matter once Soma is on the station.

Stage 3 only *adds* options: Soma-capable logic, `visitorbosses`, Free Tag.

---

## 10. Failure modes and counters

| Failure mode | Where it bites | Counter in this design |
|---|---|---|
| **Draining, tracker-dependent** (SMZ3's main complaint) | All stages, worst in long presets | Six fixed, themed, two-way portals by default. A built-in tracker page in both worlds. Cross-world hints instead of guessing. Sprint preset under 80 minutes. Recall warp. |
| **Long early stuck stretch** | S1 openings | Panther first, Morph Early, "First Crossing pays", sphere-width floor, an always-open Front Door one room from the start in both worlds. |
| **Stuck because the key is behind a locked portal** | S1 mid-game | Lock colours drawn on both maps from the start. Keycard weighting. The generator never makes the only route depend on crossing from the castle side of a locked portal. |
| **Samus trivialises the castle** (Space Jump, Screw, Speed) | S2 | Her majors are shuffled and now gate two worlds, so the generator weights them later. Samus cannot absorb souls, so soul farming and enemy-drop builds stay Soma's. Home Finales make Soma's level and equipment matter. Soma gets Samus's EXP. |
| **One hero becomes irrelevant** | S2/S3 | Home Finales, Soma-only soul economy, native-only scripted bosses, Samus-only ladder rooms (S3). Each hero keeps a job nobody else can do. |
| **Choice overload** (who goes where) | S2/S3 | Swaps only at portals and save points (S2/S3 default), never anywhere. The tracker marks each region as "Soma", "Samus" or "either", based on current logic. |
| **Portal autosave into a bad state** | S1 | Portal rooms are enemy-free and one room from a save point. Death reloads the latest save or portal, whichever came last. |
| **Points of no return** (Fusion Navigation after Ridley, escape; Aria Graham without souls) | S1 | MARS non-linear patches remove the Fusion locks and give an open escape. Graham's home door shows the Writ status before entry, and the generator never puts the last Dracula soul beyond Graham. The Finale Link means a beaten heart never strands the player. |
| **Combat scale mismatch (about 10×)** | S2/S3 only | The S1 design has no visiting combat at all. S2/S3 rescale per hero. Native-only scripted bosses. |
| **Racers dislike forced back-and-forth** | S1 | `crossover=low` and Quiet regions in Sprint. Portals are shortcuts, so most crossings save time instead of costing it. |
| **Enemy rando breaks rooms** | S1 | Within-game only. Castle uses Fuse-style ID windows with known blacklists and the 4-palette limit. Station uses MARS spriteset swaps by graphics-row size. No cross-game enemies. |
| **Logic explosion** (two heroes × two worlds) | S2/S3 | One graph per world. Items map to *skills* through one rule table per hero (Fuse's layer). Character flags appear only on edges that one moveset cannot do. |

---

## 11. Why this is fun, in plain words

- Every pickup matters to someone. Finding the Speed Booster under Big Golem or Malphas in a Sector 2 tank block is a small shock, and it sends you straight to a door you already know.
- The doors make sense. Water leads to water, the garden to the jungle, the clock gears to the boilers. You learn six links in one seed and then use them like shortcuts, because that is what they are.
- When you are stuck, the answer is in the other world: Adam tells you about the castle, and the Ancient Books tell you about the station. Crossing over feels like getting a clue, not doing a chore.
- The ending is a relay. Beat Chaos, the screen fades, and Samus is already standing outside the SA-X room. Two final bosses, back to back, with no walking.
- Each stage gives you more to decide. Stage 1 is a clean race through two worlds. Stage 2 lets you send Samus into the castle and puts a real question at every door: who goes in? Stage 3 asks it everywhere. Nothing you liked about the earlier stage goes away.
- It feels like the randomizers you already play. Aria racers keep Panther first, area rando and Graham objectives. Fusion players keep the open station, keycards and the Metroid hunt. The new parts sit on top of those.
