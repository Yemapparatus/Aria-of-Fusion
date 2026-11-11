# Wildcard loop: DOMINION (a boss board across two worlds, with a draft)

Lens: structural wildcard. This proposal drops "beat both games" and replaces it with a shared board of bosses, a draft after every kill and a finale that opens on a count. Research inputs: reports 00, 02, 04, 05, 08 and 11 in `docs/research/`. Two facts were checked on the web this session: Manticore is the Chapel boss (VGMuseum stage list), and Yakuza is fought on the Main Deck (StrategyWiki / omegametroid walkthrough).

Stage tags used throughout: **[S1]** natives only, **[S2]** Samus can visit the castle, **[S3]** Soma can visit the station.

---

## 1. Pitch, and who it is for

Samus and Soma both get stronger by taking power from what they kill: Samus absorbs Core-X and Soma takes souls by his power of Dominance. DOMINION builds the run around that. Each seed shows a **board of 20 bosses**: 11 on the BSL station and 9 in the castle. **Dominating** a boss (killing it) adds 1 to a shared Dominance count and opens a **hand of three cards** in the boss room. You keep one card, so each kill becomes a choice. Reach the required Dominance (default **7**) and both thrones open: the Operations Deck (SA-X, then Omega) and the Top Floor (Graham, then Chaos). Beating either final wins the seed. You never clear both games. You read the board, choose which seven bosses to take, decide which world each card should speed up, and cross between worlds when the board tells you to. A default seed runs 55-80 minutes, which matches the length of an Aria randomizer race.

**Who it is for**
- Aria and Fusion racers who want a combined seed that fits in a race slot, not a 3-hour SMZ3-length marathon.
- Routers. The fun is in choosing 7 of 20 bosses and choosing cards, not in clearing 244 locations.
- Casual players. "Kill 7 bosses, then pick a final" is a goal anyone understands without a tracker.
- The lead's site and community. The board is a single object that can be shown on a web page, shared as a preset and used for lockout races.

---

## 2. The loop

### Minute to minute
- Explore one world with that world's character. Pick up items, including items addressed to the other character, which are "posted" to them (see 5).
- Fight a boss. Its room fills with three **pedestals**: one Fusion card, one Aria card and one wild card. Take one. The other two go to the bottom of the deck, so they come back later.
- Check the pause-screen board: which bosses are now reachable, and in which world.
- Walk through a **portal door**. After about a second of fade the other world loads, and the other character continues there.

### Hour to hour (default "Dominion 7")
| Phase | Clock | What happens |
|---|---|---|
| Opening | 0-10 min | Opening hand in the start room. Take the first boss in each world (Creaking Skull, Arachnus-X), which needs almost no items. The first portal (Castle Corridor ↔ Main Deck) is open from minute 0. |
| Branching | 10-40 min | The board opens up. Each draft is a "which world do I push" decision. Cross-game pickups start mattering: a Fusion tank in the Reservoir holds Speed Booster for Samus, or a TRO tank holds Undine for Soma. |
| Commit | 40-60 min | Dominance 5-6. The player chooses a throne by distance and kit. Remaining hands are taken to fix weaknesses (Charge Beam for SA-X, a strong weapon for Graham). |
| Throne | 55-80 min | At Dominance 7 both thrones open. SA-X and Omega take about 5-8 min. Graham, the Chaotic Realm and Chaos take about 10-15 min. The final hit ends the timer. |

### Narrated example seed (stage 1, default settings, start = castle)

- **0:00, Castle Corridor.** Soma enters his name. The start room holds the **opening hand**: Black Panther (Aria), Missile Data (Fusion) and an Intel card (wild: "reveal the location of 2 progression items on the board map"). The racing default is Panther first, so he takes Panther. Missile Data goes to the bottom of the deck. Samus already starts with Missile Data in this preset, so in this seed the Fusion slot was in fact a Charge Beam, which also goes to the bottom.
- **0:04, Creaking Skull.** Dominance 1. Hand: Malphas / Hi-Jump / E-Tank (wild). He takes **Malphas**, because the board shows Manticore behind a double-jump ledge.
- **0:08.** The Castle Corridor portal (a plain door beside the first save room) leads to the **Main Deck**. Samus walks out of a hatch near the Main Deck save station. She has missiles. A Main Deck tank holds **Skula: "Posted to Soma"**.
- **0:13, Arachnus-X.** Dominance 2. Hand: Morph Ball / Undine / Portal Key (wild: opens a dormant portal). She takes **Morph Ball**. Arachnus normally gives Morph, but under DOMINION boss rewards are only the hand.
- **0:20, Sector 4 AQA.** Samus cannot reach Serris yet, but the AQA portal next to the AQA Navigation Room leads into the **Underground Reservoir**. Soma now has Skula, so the Reservoir is wide open. He picks up 3 items, one of which is Fusion's **Speed Booster: "Posted to Samus"**.
- **0:31.** Soma uses the Reservoir's other exits to reach the Chapel. **Manticore**: Dominance 3. Hand: Space Jump / Hippogryph / Echo card (wild). Space Jump would trivialise the station. Hippogryph opens the Top Floor and Clock Tower. He takes **Space Jump** for Samus, because the board shows 5 Fusion bosses still open and the Fusion throne is closer to the Main Deck.
- **0:38.** Back through AQA. Samus has Speed Booster and Space Jump, so **Serris** goes down: Dominance 4 (Hi-Jump card taken). **Yakuza** on the Main Deck: Dominance 5 (Charge Beam taken, since SA-X is weak to charge and freezing under MARS rules).
- **0:47.** Julius would count, but at 6000 HP against a level-14 Soma he is a trap. The player skips him. Samus goes to **Zazabi** in TRO (Dominance 6). The hand offers Wave Beam / Galamoth / E-Tank, and she takes the E-Tank.
- **0:55.** The 7th boss is **Charge Core-X** in SRX, a 3-minute detour. Dominance 7. The board flashes "Thrones open". The Operations Deck hatch, a grey Level 0 hatch under MARS, is two rooms away.
- **0:58 to 1:06.** SA-X (charged shots plus freezing), then the Docking Bay. The Omega Metroid knocks Samus to 1 energy, the SA-X core returns and gives Ice Beam, and Omega falls. Credits at **1:06**.

The same seed at **stage 2**: at 0:31 the player can carry Samus into the castle through the AQA ↔ Reservoir portal. With Morph Ball and Speed Booster she reaches Manticore 3 minutes sooner. Because a visitor made the kill, the Manticore hand is **4 cards**. Manticore's soul is posted to Soma.

---

## 3. Character rules

**Who plays where**
| Stage | Station | Castle |
|---|---|---|
| S1 | Samus only | Soma only |
| S2 | Samus only | Soma, or Samus as a visitor |
| S3 | Samus, or Soma as a visitor | Soma, or Samus as a visitor |

**When and how the character changes**
- **[S1] The character follows the world.** Going through a portal always swaps the character. No input is needed and no choice is made. This is the cheapest rule and still gives a tag-team rhythm.
- **[S2] Carry-through.** Hold **L+R** while touching a portal and the current character keeps going. This only works station → castle at S2, so it means "Samus enters the castle". Coming back through a castle portal as Samus stays Samus. Without L+R you get the native swap, as at S1. Every portal door shows a two-face icon on both maps so the player knows the choice exists.
- **[S2] Save-room tag.** In any castle save room, the save menu gets a third option, "Tag", which swaps Samus and Soma on the spot. The castle is the only engine that can host both at S2. This makes the castle a place to swap, not only a place to visit.
- **[S3] Full symmetry.** Carry-through works in both directions, and "Tag" also works at Fusion save stations.
- **Free swapping anywhere** is deliberately not offered, even at S3. Swaps at portals and save rooms give the run a rhythm and keep logic tractable. A swap is a routing decision, not a reflex.

**What each character keeps and what is shared**
- **Own and separate:** Samus keeps her energy, ammo, beams, suits and movement. Soma keeps his HP/MP, level/EXP, equipment, gold and souls. Neither sees the other's equipment in their own menu.
- **Shared (cross-game save block, about 6 KiB in the SRAM budget from report 00):**
  - the Dominance count and the per-boss dominated bits;
  - the deck and its pointer;
  - the Echo and Intel reveals;
  - the security keycards L1-L4, which are character-agnostic at S3 so Soma can open hatches;
  - three **party tokens**: Galamoth, Ancient Books and the Portal Keys.
- **Dominance scaling [S1]:** each dominated boss raises **Soma's minimum level by 2** and gives **Samus +25 max energy**. A player who neglects a world can still fight there, because power comes from the board and not only from the world you farmed. In Fusion this is a write to max energy. In Aria it is an EXP floor, the same kind of write Fuse's `levelexp` option makes.
- **Visitors [S2/S3]:** a visitor uses only their own kit.
  - Pickups for the other character are posted to them exactly as at S1.
  - A visiting Samus gets no EXP. **Half the EXP she would have earned is posted to Soma**, so castle fighting by Samus is not wasted.
  - A visiting Soma has no ammo. Fusion ammo drops he picks up become MP refills.
- **Death [S1]:** reload from the last save in the world you died in. Progress in the other world, including posted items and Dominance, is safe in the shared block (the SMZ3 buffer pattern, report 05).

---

## 4. World connection

**Default: "Six Gates". Six fixed, thematic, two-way portals.** Each joins a Fusion sector or the Main Deck to a castle area. The portal is a plain door: it replaces the destination of an existing door whose room is a dead end (so no original connection through the castle or station is lost), or a door added next to it.

| # | Station side (Fusion) | Castle side (Aria) | Theme | Open at start? |
|---|---|---|---|---|
| 1 | Main Deck: hatch beside the save station on the route from the Docking Bay (the "Concourse Save Station" area that MARS offers as a start) | Castle Corridor: the door beside the first save room | hub ↔ hub | yes |
| 2 | Sector 2 TRO: hatch by the TRO Navigation Room | Floating Garden: the area-transition room from Inner Quarters | jungle ↔ garden | yes |
| 3 | Sector 4 AQA: hatch by the AQA Navigation Room | Underground Reservoir: the transition room from Castle Corridor | water ↔ water | yes |
| 4 | Sector 6 NOC: hatch by the NOC Navigation Room | Underground Cemetery: the room before Legion's corridor | darkness ↔ graves | yes |
| 5 | Sector 1 SRX: hatch by the SRX Navigation Room (the replica's ruins) | Chapel: the transition room from Castle Corridor | ruins ↔ temple | dormant (Portal Key) |
| 6 | Sector 3 PYR: hatch by the PYR Navigation Room (Boiler side) | Clock Tower: the transition room from the Floating Garden | machinery ↔ gears | dormant (Portal Key) |

- Station-side portals sit near each sector's Navigation Room because MARS already turns those terminals into hint stations, and they sit just past the sector elevators. Each sector is then reachable through either the Main Deck elevators or its castle partner. The exact door indices come from Randovania's Fusion dock list (`door_idx`).
- Castle-side portals use the doors of Fuse's 34-entry area-transition table (report 11), so they reuse a known door-record format (16-byte records, destination room pointer at `+0`).
- **Dormant portals:** two of the six are shut until a **Portal Key** card is drafted, or until a Portal Key placed in the item pool is found. Drafting one is a strong but expensive choice, because it uses up a hand.
- **No portal in Sector 5 ARC, the Arena, the Study, Dance Hall, Inner Quarters or the Top Floor by default.** Those areas are reached only from inside their own game, which keeps "this boss is deep in its own world" alive.

**Options**
- `portals = SixGates | Shuffled | Wild`. Shuffled keeps the six station anchors and the six castle anchors but pairs them randomly. Wild (later) puts Fusion elevator tops and Aria area transitions into a single pool (MARS elevator and tube shuffle plus Fuse-style AreaRandom).
- `portal_count = 4..8`. Extra anchors: Sector 5 ARC ↔ Study, Habitation Deck ↔ Dance Hall.
- `dormant = 0..3`.
- **In-game randomization:** `aria_area = Vanilla | AreaRandomLite | AreaRandom` (Fuse vocabulary, re-implemented), `aria_boss = Vanilla | DeadEndShuffle` (Great Armor, Big Golem, Headhunter, Death, Legion, Balore), and `fusion_elevators = Vanilla | Sectors | All` (MARS). All of these are [S1].
- **All portals are two-way.** A one-way portal on a board seed makes it too easy to strand yourself away from the bosses you planned. One-way links are only offered in Wild.

---

## 5. Item pool and item model

DOMINION has two layers.

**Layer 1: the base placement (an ordinary combined randomizer) [S1]**
- All 126 Fusion locations (23 major, 103 minor; MARS) and 118 Aria locations (Fuse's list) are filled from the combined pool.
  - Fusion items: abilities, beams, missile data, keycards and tanks.
  - Aria items: the 18 progression tokens, 12 decoy souls and the treasure tiers.
- **Boss rewards are taken out of the pool.** Core-X absorption and boss souls grant nothing by themselves; the hand is the reward. That frees MARS's 11 boss majors and Aria's boss soul drops to become pedestal locations.
- **Cross-game placement rules**
  - Any item may land in either world, with two exceptions. Keycards L1-L4 never go in the castle at S1, because Samus can only use them on the station and a castle keycard is a pure detour. Each world's first sphere must hold at least two items for its own character.
  - An item for the other character shows a short message ("Posted to Soma: Undine") and its own icon: new MARS tank sprites for Aria souls, and new Aria icons at the `0x084F1060` sheet for Fusion items.
- **Logic guarantee:** the base placement alone, with **no cards ever taken**, must reach N bosses (with the per-world minimum) and at least one throne, using **native logic only**. Visitor routes are extra (see 6).

**Layer 2: the deck (the draft) [S1]**
- The seed carries an ordered **deck of about 40 cards**:
  - every progression item of both games (duplicates of their base locations);
  - 4 Portal Keys;
  - power cards: 2 E-Tanks, 2 HP Max Ups, one high-tier weapon, one Missile+PB capacity bundle;
  - wild cards: Intel (reveal 2 progression locations on both maps), Echo (see below) and Recall (one free warp to any save room in either world).
- **Dealing is dynamic.** When a boss dies, the ROM deals the top three cards **that are not yet owned**: one from the Fusion suit, one from the Aria suit, one from the wild suit. The two cards you leave go to the bottom of the deck. The generator orders the deck so that early cards unlock the most new locations in each world (the "spheres ahead"). Hands therefore feel generous, but the base layer still holds.
- **Echo rule.** When you draft an item whose base location you have not visited, that location becomes an **Echo**: it gives a small refill and marks one undrafted progression item on the map. Finding an item you already drafted does the same. A duplicate is never a dead pickup.
- **What an item means to each character**
  - S1: every item has one owner. Picking it up as the other character posts it to the owner.
  - S2/S3 (visitors): items still have one owner, but a few act on the visitor:
    - **Samus in the castle** uses her abilities against Aria gates through a Samus skill table (Fuse-style skills: Space Jump = `fly`, Morph = `slide`, Gravity = `swim`, Speed Booster or Screw Attack = `wtr_rush` at the Forbidden Area waterfall).
    - **Soma on the station** uses the 08 §4b mapping: slide or bat for morph tunnels, Black Panther for speed blocks, rush souls for screw blocks, bullet souls for missile-class weaknesses, Skula for water. Ladders are removed by room edits.
    - The keycards and the three party tokens work for whoever is playing.
- **Early-game guarantees [S1]**
  - Samus starts with Missile Data, so Arachnus-X is killable.
  - The opening hand always offers Black Panther (Aria community convention) and one Fusion mobility card (Morph Ball or Hi-Jump).
  - Creaking Skull and Arachnus-X are always in logic with the starting kit.
  - Portal 1 is always open.

---

## 6. Progression and pacing

**How the seed opens up**
- At minute 0 the player has 2 bosses in reach and 4 portals. Each boss adds a hand.
- Because a hand is dealt from the spheres ahead, about three kills unlock roughly a third of the board.
- The board is the pacing device. With 20 bosses and only 7 needed, there is almost always a reachable boss you have not taken. Being "stuck" means "this boss is not my best next target", not "I have nothing to do".

**Avoiding stuck stretches**
- The base placement is solvable with zero drafts, so the worst case is an ordinary combined randomizer, and that worst case only happens if you keep picking power cards.
- Two worlds of exits. If the castle is blocked, the next Fusion boss is usually reachable, and the reverse.
- **Board fog off by default:** every boss is on the pause board, with a reachability marker computed from your current items (the same logic the generator uses, shipped as a compact per-boss requirement table).
- Recall cards and Warp-to-Start (MARS's L in the pause menu; Fuse's `telestart` re-implemented) mean the worst backtrack is one warp plus one portal.

**Go mode**
- At Dominance N, with the per-world minimum met (default **2 per world**, so you must cross at least once), both thrones open.
  - **Station throne:** MARS's Go Mode check (`Event 63h`, which compares the Infant Metroid count with `RequiredMetroidCount`) is re-pointed at the Dominance count. The SA-X spawns, and the Operations Room hatch (Level 0) leads to her. **[S1], cheap:** this reuses MARS's own gate.
  - **Castle throne:** the Graham check at `0x080D4CEA-0x080D4D1C` is replaced by a Dominance check (the same idea as Fuse's `grahm=AllBosses` / objective modes). Graham then opens the Chaotic Realm as on the true route, so the three-souls-equipped rule disappears for everyone. **[S1].** At S2 this is also what lets **Samus fight Graham**: the gate is a count, not an equipped soul.
- Go mode usually arrives between 0:45 and 1:00 in the default preset. Throne world is the last real routing decision.

---

## 7. Win conditions and optional goals

**Default win:** Dominance ≥ N (7), at least 2 in each world, then defeat **either** final: the Omega Metroid (after SA-X), or Chaos (after Graham and the Chaotic Realm). Timing runs from name entry to the final hit, as in Aria races.

**Throne options**
- `throne = Either` (default).
- `throne = Station | Castle` (fixed; known from the start).
- `throne = Majority`: the throne is in the world where you hold more Dominance, a tie going to the seed default. The player commits to a world.
- `throne = Both`: SA-X → Omega **and** Graham → Chaos. This is the long, "beat both" mode, kept for players who want it.
- `throne = Graham only`: short castle final, no Chaotic Realm.

**Optional goals and modes**
- **Full Dominion:** all 20 bosses, then a throne. The 100% race.
- **Lockout (2 racers, outside the ROM):** each racer plays their own copy of the same seed. An mGBA/BizHawk Lua script reads the shared dominated-boss bits and posts them to a board page on the lead's site. The first racer to kill a boss claims it, and claimed bosses do not count for the opponent. First to 7 claims, then a throne, wins. Lockout turns the board into a fight over who takes Nettori first.
- **Pursuit spice (option, [S1], later):** after your 3rd Fusion kill, SA-X patrols come back on the Main Deck (MARS removes them, so this means bringing back part of the vanilla patrol scripting). Any Fusion boss kill made while she patrols deals a 4-card hand. Risk for reward, inside one engine only, which avoids cross-engine enemies.
- **Hunt variant:** `objective = Bosses | Bosses+Metroids`. MARS Infant Metroids placed as items count as half a Dominance each, so explorers can reach go mode without some boss fights.

---

## 8. Seed length target, presets and options

**Target:** 55-80 minutes for the default. That is the Aria race sweet spot (racetime `aosr` wins run 40-75 min) and about the length of a Fusion any% run.

| Preset | N / per-world min | Throne | Portals | Extras | Expected length |
|---|---|---|---|---|---|
| **Sprint** | 4 / 1 | Either | Six Gates, 0 dormant | hand 3 | 30-45 min |
| **Dominion** (default) | 7 / 2 | Either | Six Gates, 2 dormant | hand 3, Echo on | 55-80 min |
| **Contested** (race) | 7 / 2 | Majority | Shuffled | Aria AreaRandom, DeadEndShuffle, Fusion elevators Sectors | 60-90 min |
| **Lockout** | 7 claims | Either | Six Gates | external board | 50-75 min |
| **Twin Throne** | 10 / 3 | Both | Shuffled | | 1:45-2:30 |
| **Full Dominion** | 20 | Either | Wild | | 3-4 h |

**Main options:** `dominance_required` 3-20; `per_world_min` 0-5; `throne`; `hand_size` 2-4, with `visitor_bonus_card` on/off at S2+; `deck = Keys | Mixed | PowerHeavy`; `draft = on | off` (off gives a pure boss-count combined randomizer, the fallback mode); `echo` on/off; `board_fog = off | per_area | full`; `dominance_scaling` on/off; `start_world = Castle | Station | Random`; `portals`, `portal_count`, `dormant`; `aria_area`, `aria_boss`, `fusion_elevators`; the logic tiers of each game (Fuse-style `AreaTechTiers`, Randovania trick levels); Aria `levelexp` (Casual default); `visitor_logic = out | in` (S2+).

The existing Aria preset fields carry over: Panther first, the Casual EXP curve, the start shop and soul prices.

---

## 9. What each delivery stage needs

### Stage 1: natives only (the whole game already works)
- The portal transition at 6 door pairs, plus a dormant flag per portal.
- The shared SRAM block: Dominance, boss bits, deck pointer, posted items, party tokens.
- Cross-game items:
  - new MARS `Upgrade_*` IDs for Aria items;
  - a new Aria item type, or a reserved index range, for Fusion items;
  - a pickup hook in each game that posts to the shared block;
  - sprites and icons.
- **Pedestals**
  - Fusion: up to 3 tanks per room are already supported by MARS's minor-location system. Add a room-state flip keyed on the boss's major-location bit (same mechanism as `CheckEvent`), and make the tank's upgrade byte read from a runtime "hand" buffer.
  - Aria: three pickup entities spawned after the boss-defeated flag (`0x0200037E`), through an entity-spawn hook (diamondsoul's `ds_spawn` pattern). Taking one sets the sibling pickup flags.
- **Dealing code** in both engines: walk the deck, skip owned cards (reading both inventories from the shared block), fill the hand buffer.
- Go-mode re-pointing: MARS `RequiredMetroidCount` → Dominance. Graham check → Dominance.
- Dominance scaling writes.
- The pause-screen board: a new sub-screen in each game. The fallback is the Aria bestiary list plus the external web board.
- **The generator**
  - native logic for both games: Randovania Fusion DB, plus our own re-derived Aria graph;
  - base fill under the zero-draft guarantee;
  - deck ordering by spheres ahead;
  - per-boss requirement table for the board's reachability markers.
- **Enemy rando:** within each game only, if wanted (Fuse-style ID windows; MARS `random_enemies.py`). No cross-game enemies.

### Stage 2: Samus visits the castle
- Carry-through at portals (L+R) and the castle "Tag" save option.
- A Samus skill table for the castle graph (`f:samus` edges), plus the special objects:
  - the waterfall as a Speed Booster or Screw Attack push;
  - the Chronomage time stop, beaten by the Galamoth party token;
  - save statues and warp rooms usable by Samus.
- Visitor bonus card (4-card hands for visitor kills) and EXP posting to Soma.
- Samus fights Graham through the Dominance gate. No soul check is involved.
- `visitor_logic`: **out** at first (visits are optional, out-of-logic shortcuts), then **in** once the castle has been swept with Samus.
- **What it adds to the fun:** a whole new routing layer. Do you bring Samus into the Reservoir for Legion, or swap to Soma? Hands get bigger for the bold.

### Stage 3: Soma visits the station
- Carry-through in both directions and "Tag" at Fusion save stations.
- The Soma ↔ Fusion gate mapping (08 §4b): weakness-class mapping for bullet and guardian souls, keycards usable by Soma, ladder room edits, slide or bat for morph tunnels.
- A Soma-in-Fusion skill table (`f:soma` edges).
- Soma can fight SA-X and Omega. The Omega script (1 energy, then the SA-X core gives Ice Beam) needs a Soma version: give him a full MP refill and the Ice Beam-equivalent "freeze" weakness through an ice-element bullet soul.

### If stage 3 never ships
Nothing in the core loop depends on it. The board, the draft, both thrones, lockout and all presets work at S1. S2 adds the visitor layer to the castle, which is where Samus's mobility shines. Without S3 the asymmetry becomes a feature: **the castle is the shared world and the station is Samus's alone**. The castle "Tag" save rooms become the party's base camp, and Fusion bosses remain the "Samus-only" part of the board. The design is complete at S2.

---

## 10. Failure modes and counters

| Failure mode | Why it could happen here | Counter |
|---|---|---|
| Draft drags the pace (analysis paralysis) | A hand after every boss | Three cards, fixed suits (Fusion / Aria / wild), one-line card text, and pedestals in the boss room, not a menu. Taking a card is walking into it. |
| Drafts make exploration pointless | Every progression item is also in the deck | The deck holds about 40 cards for 244 locations, and you see only about 21 cards in a 7-boss seed. Most progression still comes from exploring. Echo makes base locations worth visiting even after a duplicate draft. Tuning lever: `deck = Keys` versus `PowerHeavy`. |
| Drafts break completability | Players skip key cards | The base placement is solvable with zero drafts (generator guarantee). Skipped cards go back into the deck. |
| One world gets ignored | A player picks only Fusion cards | Per-world minimum (default 2), hands with one card per world, Dominance scaling (neglected characters still level up), dormant portals that open whole areas. |
| Solved routing | Fixed boss set | 20 bosses with N = 7, a seeded deck order, shuffled portals in race presets, Aria DeadEndShuffle and area rando. |
| Tracker dependence and fatigue (the SMZ3 complaint) | Two worlds, 244 checks | You never need to clear either world. The goal is 7 icons on an in-game board. Posted-item messages name the owner. Intel and Echo reveal items on the in-game maps. |
| Combat mismatch | 10× numbers; an underlevelled Soma reaching Julius or Death; Samus without Charge at Ridley | Dominance scaling, logic with combat requirements (Randovania `Combat` templates, Fuse boss triggers), the Casual EXP curve, and Julius marked on the board with his HP class so the "trap" is visible. |
| Points of no return | Fusion Navigation rooms closing sectors, the escape, the Aria bad ending | MARS removes the sector closing and the escape lock. The Graham gate is a count, so the bad ending cannot happen. Thrones stay sealed until go mode. |
| Portal disorientation | Doors that look ordinary | Two-faced portal icons on both maps, a one-line "Gate: AQA ↔ Reservoir" banner during the fade, two-way by default. |
| Visitor trivialises the castle (S2) | Space Jump against Aria's vertical gates | Visitor routes start out of logic. Logic is still built on natives, so a visit is a speed choice, not a requirement. The visitor's 4-card bonus is the incentive, not the logic. |
| Pedestal engineering in odd boss rooms | Serris, Nightmare and Big Golem rooms with odd floors | Pedestals may sit in the room after the boss: the Core-X room in Fusion, the soul room in Aria. |

---

## 11. Why this is fun, in plain words

You open the pause screen and see twenty bosses from two classic games, and you only need seven. Every boss you kill hands you a small, real choice: do I give Samus her Space Jump or give Soma his Hippogryph? That one choice decides where you go next, so the two worlds stay tangled together without making you finish both. The doors between them are ordinary doors, so a dark Sector 6 corridor can open onto Legion's graveyard, and a flooded AQA room can open onto the Reservoir. The end comes on your terms: SA-X and Omega, or Graham and Chaos, whichever you are ready for. A seed fits in a race slot, two racers can fight over the same bosses on one board, and each later stage, with Samus and then Soma walking into the other world, adds new choices to a game that is already complete.
