# Gameplay loops: the panel's conclusion

Design panel conclusion, bootstrap phase, 2026-11-10. Written for the project lead and the orchestrator.

**Inputs.**
- Five loop proposals in `docs/design/loops/`: race ("Crossfade"), adventure ("Twin Eclipse"), duo ("Duo Relay"), staged ("Two Hearts") and wildcard ("DOMINION").
- Three judges' scores: player experience, logic and engineering realism, community and onboarding.
- Research reports 00, 02, 04, 05, 08 and 11, plus `feasibility-randomizer-core.md` for the connector census.
- The lead's direction in `docs/design/00-lead-directives.md`, which outranks all of the above.

**Stage tags.** These are the engineering order, not the destination:
- **[S1]** natives only: Soma in the castle, Samus on the station, with cross-game items and a joined map.
- **[S2]** Samus can also be in the castle.
- **[S3]** Soma can also be on the station.

The destination is both heroes everywhere, with changing hero allowed at any moment.

**What changed since the proposals.** All five proposals were written for a handful of special portals and for swapping only at doors or save rooms. The lead has since asked for three things:
- One interleaved world: walk from Sector 1 through a side tube into the Dance Hall.
- Crossings that feel like any one-second door.
- Free character swapping as an engine capability.

Every finalist below has been reworked to fit that. Where a proposal's mechanic no longer survives, this document says so.

Room and door names marked *(candidate)* still need checking against the cvaos and Fuse door tables and the Randovania Fusion dock list.

---

## 1. The short answer

**Build "Two Hearts, One World" first.** The two maps form one world, and the default connection pool mixes both games' area exits:
- Aria's 16 sector-boundary links.
- Fusion's 6 sector tubes and its elevators.
- A budgeted handful of added side hatches at sector edges.

With that pool, an SRX tube can open onto the Dance Hall. The seed ends when both hearts fall:
- **Chaos**, behind Graham's Writ: three Dracula-soul tokens plus two boss objectives, at least one of them a Fusion boss.
- **The Omega Metroid**, behind the SA-X and a count of Infant Metroids, several of which are carried by Aria bosses.

Neither world can be skipped.

**Character model: one body, changed in place.** You are always one hero, standing where you stand. At S1 the world picks the hero: crossing out of the castle hands control to Samus at the far side of the door. From S2 (in the castle) and S3 (everywhere), you can swap to the other hero on the spot at any time. The swap is refused only where the incoming hero cannot physically fit or where a scripted fight cannot host them, and the refusal is predictable.

**What keeps both heroes worth playing under free swap.** Swap scarcity does not do it. These things do:
- Signature verbs: only Soma takes souls and levels up; only Samus climbs ladders, grabs ledges and absorbs Core-X.
- Typed gates.
- Shared vitality.
- EXP routed to Soma.
- Home Finales.

**Seed length:** about 1:45-2:15 at race pace and 3-4 hours casual.

**Presets from the same core:**
- **Crossfade Seals**, a 60-85 minute race in which bosses from either world pay Seals.
- **Separate Paths**, where both heroes exist at once in different places and swapping jumps to wherever the partner stands. This is the panel's answer for the lead's "either character can exist between worlds".

This order is fun at S1, gets a moment-to-moment toolbox at S2, and becomes the full two-game Portrait of Ruin at S3.

---

## 2. Character swapping: the options, what they do, and the recommendation

The lead has not decided how swapping should work. The engine must therefore support a hero change at any moment and place, and each mode picks its own rule. This section lays out the real options for these two games.

### 2.1 First, two questions that are often mixed up

**Question A: one body or two bodies?**
- **One body (in place).** The hero you swap to appears exactly where you stand. The other hero has no position. This is the Portrait of Ruin feel: Jonathan and Charlotte, one screen, one button.
- **Two bodies (parked partner).** Both heroes stand somewhere in the world. Swapping hands control to the partner *where they were left*, which may be in the other game.

These are different games:
- One body turns swapping into a toolbox: Soma slides the gap, then Samus bombs the floor.
- Two bodies turns swapping into a positioning puzzle with two anchors: Samus waits at the AQA tube while Soma climbs the Clock Tower.

Four of the five proposals silently assumed one body. Duo assumed two. Finalists 1 and 2 use one body. Finalist 3 uses two.

**Question B: when may you swap?** The options are in 2.2.

### 2.2 The options for when you may swap

| Option | What it means in these games | Pacing | Logic | Fun | Earliest stage |
|---|---|---|---|---|---|
| **Bound** (the world decides) | Castle means Soma and station means Samus. Walking from the Dance Hall into the SRX tube hands control to Samus at the far side. No input is involved. | Each crossing is a forced change of rhythm. In an interleaved world that happens every few minutes, which is fine because the fade is one second. | Simplest. A crossing edge also sets the character. This is SMZ3 logic. | SMZ3 with a tighter map. No hero decisions at all. | **S1**. Kept forever as a purist and couch-relay option. |
| **Relay rule** at crossings | You keep your body through a crossing if that hero may be in the destination. Otherwise the native takes over at the door. | Same as Bound until a visiting hero exists, then crossings stop forcing changes. | Each crossing edge carries "if the current hero is not allowed, switch". It degrades predictably when a visiting hero arrives late or reduced. | Invisible. It just behaves sensibly. | S1 (the same as Bound), more useful at S2 and S3. **The panel recommends this as the crossing behaviour in every mode.** |
| **Swap at places** (save rooms, Navigation rooms, warp rooms) | Tag at an Aria save statue or a Fusion save station. Aria has 20 save points and 8 warp points. | Adds walking to the nearest save room every time the wrong hero is out. In an interleaved world this mostly costs time. | **Path-dependent:** a location needs "hero X can reach it from a tag point". That is harder for the generator than free swap. | A legible routing choice for commentators ("tag now or later"), but mostly friction. | S2. |
| **Swap with a cost or cooldown** | Free swap, but with a lockout (for example 1-2 s), an MP or energy cost, or N charges refilled at saves. | A cooldown stops animation-cancelling and i-frame tricks. A resource cost turns the swap into a decision. | Same as free swap if the cost is small. A real resource cost makes logic depend on MP or energy, which should be avoided. | A short lockout is invisible to most players. Resource costs feel bad in a platformer. | S2. |
| **Free swap, in place** | Press the swap input anywhere. The other hero appears where you stand after a short swirl of about 20 frames. Refused in a few predictable places (2.4). | No dead walking, so the world graph stays the only travel cost. Risk: too much choice in every room. | **The simplest of all for the generator.** A location needs (union of both heroes' skills) at swap-safe nodes, plus a few character-only edges. | The richest moment-to-moment play. Risk: "always play the strongest hero" (handled in 2.5). | S2 in the castle, S3 everywhere. |
| **Free swap, two bodies** (switch to the partner where parked) | Swap is still available at any time, but it jumps to the partner's spot, which can be in the other engine (one-second fade). | Creates a two-anchor fast-travel network. Positioning becomes the puzzle. | Two-agent search. Tractable if a parked partner moves only when played (finalist 3). | Clever and distinctive, but the most mentally tiring (the SMZ3 "draining" complaint, doubled). | S1 in a reduced form (each hero parked in their own world), complete at S3. |
| **One hero per seed** (Lone Hunter) | "Samus only" plays the whole interleaved world as Samus. "Soma only" plays it all as Soma. | Pure single-hero metroidvania. | One skill table per world. Very clean. | The best onboarding mode: a Fusion player can do everything as Samus. | Samus-only at S2 (castle) and in full at S3; Soma-only at S3. |
| **One hero per region** | The generator tags regions as Soma-only or Samus-only, for example "the Clock Tower is Soma's this seed". | Adds texture, but feels arbitrary. | Easy: edges are tagged by region. | Weak. It reintroduces the restriction the lead wants gone. | S2. Not recommended. |
| **Rules by mode** | Each preset picks one of the above. | | | | Any stage. **The panel recommends this:** the engine supports everything, and presets choose. |

### 2.3 What free swapping does to each game's gates (concrete)

**Castle, at S2.** Samus answers almost every Aria movement gate:
- Space Jump covers `hippogryph`, `float` and `bat` heights.
- Hi-Jump with wall jumps covers most `malphas` ledges.
- Morph Ball covers slide gaps, if Aria gaps are at least 16 px. Report 00 C3 says Aria collision cells are probably 32 px, which makes this likely. Still to confirm in mGBA.
- Gravity covers `skula`.
- Speed Booster or Screw Attack covers the waterfall, once custom collision exists.

Under free swap, finding Space Jump therefore opens the Clock Tower and Top Floor for the party, not just for Samus. Two things keep this in check:
- **Her majors are shuffled across both worlds and weighted later**, because they now gate two worlds. This is the adventure proposal's "late-flight rule", generalised.
- **Typed gates remain:**
  - Galamoth is a team flag for Chronomage's time stop.
  - Graham's door, Hammer's shop, soul statues and enemy soul drops are Soma's.
  - The waterfall accepts a rush soul, or Speed Booster or Screw Attack.

**Station, at S3.** Soma answers some Fusion gates through report 08 §4b:
- Skeleton Blaze slide or Giant Bat for morph tunnels, *if* slide clearance is 16 px or less.
- Black Panther or a rush soul for speed-boost blocks.
- A rush soul or Kicker Skeleton for screw blocks.
- Bullet souls for missile-class weaknesses.
- An AoE guardian for Power Bomb blocks.
- Skula for flooded rooms.

Some gates have no Soma answer and stay **Samus-only edges**: ladders and ledge grabs. Data-room downloads and Core-X absorption are also Samus's.

Under free swap none of these are walls. You press the swap input in front of them. That is the point: each gate asks "who is right for this room?", and the answer costs one second.

**Fights.** Swapping mid-fight is the most fun version of the premise. Examples:
- Big Golem: Soma's melee for the arm, then Samus's charged Wave Beam from range.
- Nettori-X at S3: Soma's Valkyrie bullets for the bulbs, then Samus with missiles.

It is also the most exploitable, so 2.4 refuses swaps only in **scripted, native-only arenas**:
- On the station: Zazabi-X, B.O.X. and B.O.X. 2, Nightmare-X, the Core-X sequences, SA-X and Omega.
- In the castle, under Home Finales: Graham, Julius and Chaos.

Everywhere else, swapping during a fight is allowed. This follows staged's visiting-boss allowlist.

### 2.4 Rules that make "swap anywhere" predictable and fair

**Refusal or deferral.** A refused swap plays a short buzz, and a queued swap fires on the first safe frame.

| Case | Behaviour |
|---|---|
| Airborne | **Deferred until grounded or swimming.** This blocks mid-air chaining such as Malphas, then a Space Jump spin, then Malphas again, which would otherwise bypass any height gate. |
| Incoming hitbox does not fit | Refused. Examples: Soma inside a one-block morph tunnel; Samus standing (31 px tall) under a ceiling Soma crouch-slid beneath. |
| Native-only boss arena, escape timer, Chaotic Realm, cutscene, door or elevator transition, mid-ladder or ledge hang | Refused. Shown by a greyed portrait on the HUD. |
| Hero not yet allowed in this engine at the shipped stage | Refused. At S2 on the station, the Soma portrait is greyed. |

**State carried across a swap.**
- No momentum carries over.
- Speed Booster and shinespark charge are cleared.
- The swap grants no invulnerability.
- Each hero keeps a separate health pool.
- The incoming hero arrives with its own HP or energy. Swapping out at low health is allowed: it is the Portrait of Ruin tactic, and combat tuning accounts for it.
- A hero at 0 cannot be swapped to (only relevant to the Separate Paths and Team modes).

**Visible cost instead of a hidden cooldown.** The swirl of about 20 frames is the cost, and you can be hit during it. A swap pip on the HUD refills about 1 s later. Viewers can read it, which answers the community judge's objection that an invisible cooldown cannot be followed on stream.

**Logic.** One graph per world. Items map to skills through per-(hero, world) tables (Fuse's items, skills and edges layer). A character flag appears only on edges where the movesets differ. Nodes are tagged swap-safe. Under free swap, the search is single-agent over the union of skills, with swaps allowed only at swap-safe nodes. Mid-air swaps never enter logic.

### 2.5 The failure mode of free swapping, and its answer

**The failure.** If swapping costs nothing and both heroes are equal, players play whoever is strongest, and the other hero becomes a key they press at gates.

**The answer is identity, not scarcity:**
1. **Only Soma claims souls.** If Samus kills a soul-bearing enemy or boss, the soul orb lingers until Soma touches it. Enemy soul drops are Soma's. Soul statues are Soma's.
2. **Every kill feeds Soma's EXP.** Samus's castle and station kills route their EXP to Soma, so a Samus-heavy route does not leave him under-levelled for Graham.
3. **Only Samus absorbs Core-X and downloads data rooms.** If Soma kills an allowlisted Fusion boss at S3, the Core-X lingers until Samus touches it.
4. **Typed gates.** Ladders and ledge grabs are Samus's. Chronomage is passed with Galamoth as a team flag. Graham's door and Hammer's shop are Soma's.
5. **Shared vitality.** An Energy Tank also gives Soma an HP Max Up. A Missile Tank also gives an MP Max Up. The Aria item codes are still to be confirmed. Neither hero falls behind in durability.
6. **Dominance floors (option).** Each boss kill raises Soma's minimum level and Samus's max energy, so swapping into the neglected hero is always viable.
7. **Home Finales (default).** Soma meets Graham, Julius and Chaos, which keeps Aria's vanilla equip check intact. Samus meets the SA-X and Omega, which avoids porting the scripted 1-energy and Ice Beam sequence to Soma. **Under free swap the home door swaps you automatically on entry.** There is no prompt and no ritual. This fixes the community judge's "pure friction" objection.

### 2.6 Recommendation

**The engine** supports:
- an in-place, one-body swap in each engine as soon as that engine can host both heroes;
- a cross-engine switch to a parked partner, which reuses the crossing machinery;
- the Relay rule at every crossing.

None of these bakes in a rule.

**The default rule for the flagship and race presets** is free swap in place. It has the refusal and deferral rules in 2.4, the visible swirl cost, and the identity rules in 2.5.

**Other modes:**
- **Bound** stays a permanent option (purist, couch relay, and the S1 behaviour).
- **Lone Hunter** (one hero per seed) is a seed-variety and onboarding mode.
- **Separate Paths** (two bodies) is finalist 3.
- **Swap at places** is available as a race challenge setting, never as a default.
- **One hero per region** is not recommended.

**Before the visiting heroes exist (S1)**, see question 2 in section 8. The panel leans towards:
1. Shipping the first playable with **Bound plus the Relay rule**.
2. Then trying a cheap **"Call partner"** pause action that switches to the other hero at the last door they passed in their own world. This uses the same machinery as a crossing. It gives the lead a feel for "swap at any time" at S1, and it is also the first half of Separate Paths.

---

## 3. The three finalists

They are deliberately different:
- **Finalist 1** is an exploration adventure with two required finales.
- **Finalist 2** is a boss-count race on a culled world.
- **Finalist 3** changes the character model to two bodies.

All three honour the lead's direction:
- one interleaved world;
- walk-through crossings with a fade of about one second, no title screen, menu or save prompt;
- the engine able to swap at any time.

### 3.1 Finalist 1: "Two Hearts, One World" (the flagship)

*Built from staged's goal structure, with adventure's discovery and echoes and race's pacing tools. All three judges ranked staged first or second.*

**Pitch.** Dracula's castle and the BSL station are one building now. Walk out of the Dance Hall's east door and you are in the SRX tube. Take the AQA elevator down and the doors open onto the Underground Reservoir. Each world hides the other hero's keys: Malphas in a Sector 2 tank block, Speed Booster on Big Golem.

The seed ends when both hearts fall:
- Chaos, behind Graham's Writ, which names Fusion bosses.
- The Omega Metroid, behind the SA-X and an Infant Metroid count, part of which is carried by Aria bosses.

Hint-givers in each world talk about the other world. When one world stalls, the answer is behind the next tube.

**Who plays where, and how the hero changes.**
- [S1] Bound with the Relay rule: castle means Soma, station means Samus. A crossing changes the hero at the door.
- [S2] In the castle you can free-swap in place between Soma and Samus. Crossing to the station hands control to Samus (Relay rule).
- [S3] Free swap everywhere.
- Default throughout: Home Finales, with an auto-swap at the home door.
- Options: Bound, Lone Hunter, Swap at places.

**World connection.**
- **The default is a mixed connection pool:**
  - Aria's 16 physical sector-boundary links (32 door records, all left or right edges; 9 of them touch the Castle Corridor).
  - Fusion's 17 area connections (34 records): 6 horizontal sector tubes and the vertical elevators (Main Hub to Sectors 1-6, Operations Deck, Habitation Deck, Restricted Lab).
- **Pairing rules:** connections are coupled and two-way, and facing-compatible. Aria edges pair with Fusion tubes or added side hatches. Elevators pair with elevators, or with an Aria vertical door only if one survives room review.
- **Fusion has few horizontal ends** (6 tubes, 12 ends, against Aria's 32). So the pool is topped up with **6-10 added side hatches at sector edges** (room edits, budgeted and listed), preferably beside Navigation rooms. Those rooms already sit by each elevator and become hint terminals under MARS. This is what makes "Sector 1 side tube into the Dance Hall" a normal seed and not a rare one.
- **Excluded from the pool:** Fusion `LOAD_EVENT_BASED_ROOM` doors (33), boss rooms, the Restricted Lab and escape route, and the Forbidden Area and Chaotic Realm entries.
- **Arrival rule (`arrival_free`):** from every arrival you can walk back out with no items, as every hero allowed there. Hazard sectors (PYR heat, ARC cold, AQA water) are never the only exit of a sphere-0 region.
- **Death and saves:** a save point within about 2 rooms of every cross-engine boundary, with save statues or save stations added where none exist.
- **Fade banner:** a one-line banner ("SRX tube → Dance Hall") during the fade.
- **Combined world-graph page** on the pause screen of both games. Links are pinned the first time you pass through them, from either side, with the destination name and the Fusion lock colour ("Waterworks: GREEN"). Both native maps stay as they are.
- **Beginner layout "Neighbours"** fixes about 8 thematic interleaves so seed 1 is learnable:
  - Castle Corridor and Main Deck
  - Underground Reservoir and AQA
  - Floating Garden and TRO
  - Clock Tower and PYR
  - Underground Cemetery and NOC
  - Chapel and SRX
  - Study and Habitation Deck
  - The Arena and ARC
- **Labyrinth** adds Aria AreaRandom and MARS elevator and tube shuffle in the same pass.

**Item model.**
- **Locations:** about 252. Fusion 126 (MARS: 23 majors and 103 minors), Aria 118, plus about 8 Aria boss-kill checks: Creaking Skull, Manticore, Great Armor, Big Golem, Headhunter, Death, Legion and Balore.
- **One team inventory.** Pickup text names the owner ("SOMA: Malphas", "SAMUS: Speed Booster").
- **Progression crosses at about 35%** of each hero's progression placed in the other world (option 20/35/50). **Minors stay home:** tanks stay on the station and Aria treasure in the castle, so each world looks and pays like itself. A mixed option exists.
- **Keycards L1-L4** are team items and sit on cross-game links as Fusion-side hatch locks, using MARS `door_locks`. Finding L3 in the Study and knowing it opens a route into PYR is the clearest "one world" moment.
- **Dracula souls (Flame Demon, Giant Bat, Succubus, or the seed's draw)** are placed tokens in either world. Ancient Books name their world and area.
  - Default: they must be **equipped** at Graham, the vanilla check, which works because Soma is the home hero.
  - Option "Writ by ownership": a flag check, needed if finales are opened to Samus.
- **Echo bosses (option, on in Tour):** killing a boss announces and weakens its pair. Creaking Skull pairs with Arachnus-X, Big Golem with B.O.X. 2, Death with Nightmare-X, Julius with the SA-X.
- **Kindred twins (option "Simple Keys"):** one pickup grants both halves of a pair:
  - Hi-Jump and Hippogryph
  - Space Jump and Giant Bat
  - Speed Booster and Black Panther
  - Screw Attack and a rush soul
  - Morph Ball and Skeleton Blaze
  - Gravity Suit and Skula

  This halves the movement keys a newcomer learns. It is off by default, because under free swap it blurs identity.
- **Early guarantees:**
  - Panther FirstAlways.
  - Morph and Missiles early (SMZ3's lesson).
  - At least 2 progression items for the *other* hero in sphere 0-1.
  - A sphere-width floor that rejects any sphere opening fewer than 4 new checks or opening checks in only one world for two consecutive spheres.

**Win condition: Two Hearts.**
- **Castle heart:** Graham's Writ, made of the 3 Dracula tokens plus 2 boss objectives, at least one a Fusion boss (for example Nettori-X). Then Graham, Julius and Chaos.
- **Station heart:** N of M Infant Metroids, by default 8 of 12 with at least 3 on Aria bosses. Then the SA-X (MARS's `RequiredMetroidCount` go mode), the escape and Omega.
- **Either order.** A **Finale Link** opens after the first heart falls (Top Floor ↔ Operations Deck), so the second finale is one door away. Credits roll after the second.
- **Go mode is targeted at 60-90%** of the estimated seed time, and seeds outside that band are rerolled.

**Seed length.**

| Preset | Race pace | Casual | Notes |
|---|---|---|---|
| Default | 1:45-2:15 | 3-4 h | |
| Tour | 2:15-2:45 | 3.5-4.5 h | Recall, compasses, hints on every terminal, Echo on |
| Labyrinth | 2:30-3:30 | 5 h+ | |
| Short Story | about 1:15 | about 2 h | One heart, 4 of 6 Metroids, Writ of 3 tokens only |

**Narrated example (default preset, at S3 with free swap).** Settings: mixed boundary pool; Writ = Flame Demon, Giant Bat, Succubus, defeat Nettori-X, defeat Death; 8 of 12 Infant Metroids.

- **0:00 Castle Corridor, as Soma.** Panther from the first soul statue. A candle gives "SAMUS: Missile Data". The world-graph page shows one known link: the Castle Corridor's east boundary, which in this seed leads to the Main Deck (the start link is always known).
- **0:05 Creaking Skull.** Swap to Samus mid-fight: missiles from range while the skull winds up. Back to Soma for the kill. The orb lingers until Soma touches it, so the soul is his. The boss check gives **Infant Metroid 1/8**.
- **0:09 East boundary.** One-second fade, and Soma walks out into the Main Deck. He stays Soma: the Relay rule keeps your body when it is allowed.
  - A Fusion missile block bars the Quarantine Bay. Swap to Samus and fire a missile.
  - Morph Ball is behind it. A one-block morph tunnel follows. Swapping to Soma there buzzes (no clearance), so Samus rolls through.
  - Arachnus-X: the Core-X gives **Malphas**. Samus absorbs it; it goes to Soma's soul list.
- **0:20 Sector 1 SRX through its elevator.** A ladder shaft (Samus-only edge) leads to the SRX Navigation room: "*The Study keeps the L1 keycard.*"
  - The SRX east tube is a new link. It opens onto the **Dance Hall**, the lead's example.
  - Soma has Malphas but no slide. The Dance Hall's low gap takes Samus's Morph Ball. Swap, roll, swap back.
  - Big Golem: Soma fights the arms and Samus finishes from range. The orb lingers until Soma takes **Skeleton Blaze**. The boss check gives "SAMUS: Speed Booster".
- **0:40 Study** via the Dance Hall's west door, as Soma. Great Armor's boss check gives **L1**, the keycard the SRX terminal named: a Fusion item found in the castle.
- **0:55 The middle game.** About 25 minutes as a party:
  - Soma's Skula opens the Reservoir; its lower boundary door is this seed's AQA link.
  - Samus with Speed Booster clears AQA. Serris-X is on Soma's allowlist, but its speed-dependent fight suits Samus's missiles. The reward is **Undine**.
  - Undine opens the Floating Garden. The Floating Garden links to TRO, where a horizontal ladder is Samus's. Nettori-X: swap allowed, Soma's bullet souls hit the bulbs (missile-class weakness), Samus finishes. **Writ objective 1.**
- **1:20 Clock Tower** via an added PYR side hatch, which this seed pairs with the Clock Tower. PYR heat without Varia is a logic hazard, so the arrival room is cool and the route avoids heat.
  - Death is Soma's fight by choice, not by rule. Samus's Space Jump is still unfound.
  - **Writ objective 2.** Infant Metroid 6/8.
- **1:40** The last Dracula token, Succubus, is in an NOC tank block, named by Ancient Book 3. Infant Metroids 8/8 come from Balore in the Arena and a TRO tank. Both pause screens show **GO MODE**.
- **1:48 Castle first.** Top Floor. You approach Graham's door as Samus; the door auto-swaps to Soma with the three souls equipped. Graham, Julius, Chaos.
- **2:02** The Finale Link fades to the Operations Deck as Samus. SA-X, escape, Omega with the Ice Beam via the SA-X core. **2:12.** Combined credits, with Fusion's ending picture chosen by combined time.

**The same seed at S1 (Bound).**
- At 0:09, crossing into the Main Deck hands control to Samus at the arrival door.
- The Dance Hall gap needs Soma's own slide, Skeleton Blaze, which here is behind Big Golem. So the Dance Hall becomes a later visit: Samus reaches it through the SRX tube only once Soma can follow.
- The route is longer, about 15-20% at this layout, with more crossings and no swap decisions.

It is still a strong interleaved crossover: the stage-1 loop is "push this world until it stalls, step through the next tube, read the other world's hint".

**At each stage.**
- **S1:** interleaved world, Bound plus the Relay rule, Two Hearts, cross-world hints, Writ with Fusion bosses, Metroids on Aria bosses, the world-graph page, and the Finale Link. This is complete and shippable. Report 05 explains why it should be fun: SMZ3's proven loop, with three improvements:
  - lock colours readable from the other world;
  - hints that send you across;
  - interlocked finales.
- **S2:** free swap in the castle. Samus is the fast scout who cannot claim souls. Soma is the claimer who levels. Each castle room becomes a "who is right here?" question. Space Jump and Screw Attack are weighted late.
- **S3:** free swap everywhere. Soma's soul answers to Fusion gates, Samus-only ladder edges, the visiting-boss allowlist and lingering Core-X.

**Main risk.** A mid-game drain on a 252-location interleaved world. This is SMZ3's "draining" plus disorientation across two map styles. Countermeasures:
- the sphere-width floor and the 60-90% go-mode band;
- cross-world hints and owner-tagged pickups;
- the world-graph page and the pause tracker page;
- the Neighbours layout for seed 1;
- optional Quiet regions.

Honest caveat: the 1:45-2:15 race-pace figure is a design target. It must be recalibrated from playtests, and it is too long for a weekly race. That is finalist 2's job.

### 3.2 Finalist 2: "Crossfade Seals" (the race format)

*Built from race's Seal goal and pacing tools, with wildcard's boss board, Dominance scaling and Lockout, and the community judge's season map. The community judge ranked race first.*

**Pitch.** The same one world, culled to race length. Every boss in either game drops a **Seal**. There are 19 Seal bosses:
- 11 Fusion: Arachnus-X, Charge Core-X, Zazabi-X, Serris-X, B.O.X., Mega Core-X, Yakuza-X, Nettori-X, Nightmare-X, B.O.X. 2 and Ridley-X.
- 8 Aria: Creaking Skull, Manticore, Great Armor, Big Golem, Headhunter, Death, Legion and Balore.

Collect **8 Seals, at least 3 from each world**, and both throne doors open. Kill either heart to stop the clock. The goal fits on a racetime room title ("Crossfade 8"). One Seal counter on both HUDs turns gold at go mode, which a stream viewer can read in five seconds.

**Who plays where, and how the hero changes.** The same engine rule as finalist 1:
- S1 Bound with the Relay rule.
- S2 free swap in the castle.
- S3 free swap everywhere.

In race presets, the swap pip (a lockout of about 1 s) and the refusal list are part of the published ruleset. Using a swap to cancel damage or an animation is legal because it is deterministic and visible.

Variants:
- "Tag at saves", a racer challenge.
- "Solo Samus" from S2 and "Solo Soma" at S3, a seed of the week.

Home Finales are on: the castle heart is Soma's (auto-swap at Graham's door) and the station heart is Samus's.

**World connection.** The mixed pool as in finalist 1, with two race-specific changes:
1. **Season map.** The connection layout is fixed for a month while items reshuffle every week. Racers learn a mixed layout the way SMZ3 racers learned four portals, without the mix being reduced to fixed portals.
2. **Links are known at start.** All links are drawn on the world-graph page from the first frame, because a race should reward routing, not door-scouting.

"Neighbours" is the tutorial layout.

**Item model.**
- Same team inventory and owner-tagged text as finalist 1.
- **About 33 progression items:**
  - Samus: 21, including keycards.
  - Soma: 12 movement tokens: Grave Keeper, Skeleton Blaze, Malphas, Kicker, Hippogryph, Galamoth, Flying Armor, Giant Bat, Black Panther, Undine, Skula, one rush soul.
- **Ancient Books become hint items.** Dracula souls leave progression, because the Graham gate is the Seal count and the bad-ending trap disappears.
- **Progression souls are pickups, never random drops.**
- **Quiet areas, named on the file-select screen:** about half of the 20-odd areas hold only filler. Their bosses still pay Seals, so a racer may raid a quiet area for a quick Big Golem.
- **Shared vitality** is on.
- **Dominance scaling** is on: each Seal raises Soma's level floor by 2 and Samus's max energy by 25. This matters most in a race: a runner who leaned on the station must still be able to walk into the Top Floor.
- **Hammer "Supply Run":** Hammer's shop sells one Energy Tank and one Missile Tank for Soma's gold.
- **Hints:** Navigation rooms and Ancient Books talk only about the other world.

**Win condition.**
- 8 Seals with at least 3 per world.
- Then **either heart**: Graham, Julius and Chaos (Graham gated by the count; the `0x080D4CF0` equip check is replaced), or the SA-X and Omega (Seals written into MARS `RequiredMetroidCount`).
- The last real routing decision is which throne is closer and which kit you hold.

Variants:
- **Twin Thrones:** both hearts; long-race night.
- **Seal Sprint:** 5 Seals, 2 per world.
- **Full Seals:** 19 Seals.

Timing runs from name entry (castle start) to the final hit, per `aosr` convention.

**Seed length.**
- Crossfade 8: 60-85 minutes, enforced by a par estimator that walks the spoiler route and rejects seeds outside the band.
- Seal Sprint: 40-55 minutes.
- Twin Thrones: 85-110 minutes.
- Retune at every stage. Wider logic (Samus in the castle) shortens seeds, so S2 presets raise the Seal count.

**Optional spice: the Dominion draft** (weekly, not default). After each Seal, choose 1 of 3 **power or wild cards**:
- E-Tank;
- HP Max Up;
- a high-tier weapon;
- Intel (reveal 2 progression items);
- Recall (one warp to any save room).

The deck holds at most 3 progression cards. This fixes wildcard's flaw: no progression item exists twice, so world pickups keep their jackpots.

**Lockout:** two racers on one seed. A Lua script reads the shared boss bits and posts claims to a board on the lead's site. First to 8 claims, then a heart.

**Narrated example (Crossfade 8, at S2).** Quiet this week: Dance Hall, Inner Quarters, Arena, Sectors 5 and 6.

- **0:00 Castle Corridor, as Soma.** Panther. Creaking Skull: **Seal 1 (castle 1)**. Soul pickup: "SAMUS: Morph Ball".
- **0:06** The Castle Corridor's south boundary is this season's Main Deck tube. As Soma at S2, the Relay rule hands control to Samus at the door. Arachnus-X: **Seal 2 (station 1)**, reward "SOMA: Malphas". Yakuza-X is out of reach. TRO via elevator: Zazabi-X, **Seal 3**, reward "SAMUS: Hi-Jump".
- **0:22** The TRO side hatch leads into the Floating Garden. Samus walks in and **stays Samus** (S2). The Garden's upper ledges take Hi-Jump and wall jumps. A soul statue holds Undine. Swap to Soma at the statue: the soul is Soma's to claim, one second. Swap back.
- **0:31 Chapel** through the Garden's lower boundary. Manticore: swap in, Soma's melee, **Seal 4 (castle 2)**. The board on the pause screen shows Big Golem's marker turning reachable, even though the Dance Hall is quiet.
- **0:40 Route split.**
  - Runner A takes Big Golem in the quiet Dance Hall: **Seal 5 (castle 3)**, a 4-minute raid. Then Death through the Clock Tower with Samus's wall jumps: **Seal 6**.
  - Runner B goes through the AQA tube for Serris-X and Speed Booster: Seals 5 and 6. B now has Speed but only 2 castle Seals.
- **0:58** Runner A: Nettori-X in TRO, **Seal 7**. Ridley-X in SRX with Charge Beam, **Seal 8**. The counter turns gold.
- **1:04** A is in SRX, so the station heart is two elevators away. SA-X, escape, Omega. **1:17.**

**At each stage.**
- **S1:** complete. Seals, board, quiet areas, either heart, season map, Lockout, Supply Run. Bound swap only.
- **S2:** castle free swap. A new route layer: does Samus clear the Clock Tower climb, or does Soma? The Seal count is raised to hold length.
- **S3:** symmetric, and swap routing becomes a core race skill.

**Main risk.** Two related problems:
- Seals make exploration secondary, and quiet areas feel like hand-holding to Aria veterans used to full castles.
- Boss fights carry the run, so combat balance across the 10x numbers gap (report 08 §4c) decides fairness.

Countermeasures:
- quiet areas are a setting;
- the season map rewards learning;
- dead-area bosses still pay;
- per-hero damage rescale with scaling floors.

Honest caveat: the per-world minimum of 3 is a guess. Race data must set it.

### 3.3 Finalist 3: "Separate Paths" (two heroes, two bodies)

*Built from duo's two-body model and signature places, with adventure's Relay rule, realism's "resume at the last door" rule, and duo's Team Relay. This is the panel's answer to "either character can exist between worlds" taken literally. The realism judge ranked duo second.*

**Pitch.** Samus and Soma are both in the world at once, each where you left them. Press swap at any time and control jumps to the partner. If she is in the other game, that is a one-second fade, like a door.

You are never asked "who fits this room?" without first being asked "where is she standing?" Soma climbs the Clock Tower to open the link that drops into PYR, not for himself, but so that Samus, two areas away, has a route in. Meanwhile Samus waits at the AQA tube with Gravity, ready for the Reservoir.

Each hero only moves when played. Two anchors, one team inventory.

**Who plays where, and how the hero changes.**

| Stage | What it looks like |
|---|---|
| [S1] reduced | Each hero lives in their own world: Soma in the castle and Samus on the station. **Swap** (pause or input) jumps to the partner at the entrance of the last door they came through: a spawn both engines already support, and a state the player was already in. A **crossing** also hands over to the partner, who is *pulled* to the far side of the crossing. This is duo's portal pull, and it is the S1 spatial decision. |
| [S2] | The castle is shared ground. Samus can walk into the castle and stay there, and both bodies may be in the castle at once. |
| [S3] | Both heroes go anywhere. A crossing keeps your body (Relay rule). Pulls become an option, triggered by holding the swap input through a crossing. |

**"Regroup" (S2+):** when both heroes stand in the same save room, they can merge into one-body play (free swap in place, as in finalist 1) until you choose to split again. So the one-body toolbox is still there, at the cost of walking both heroes together.

- **Disabled during:** the escape timer, native-only boss arenas and the Chaotic Realm.
- **Separate health pools.** A hero at 0 HP cannot be swapped to.

**World connection.** The same mixed pool and world-graph page. The parked partner shows as a portrait dot on both the world graph and the native map. This is duo's relay card, moved to the pause page and the fade banner ("Samus: SRX, 3 rooms from the Dance Hall tube").

**Item model.**
- **One team inventory with instant delivery.** Pickups for the absent hero are written to the shared block on pickup, so a death never loses them.
- **Signature places,** which make *where* each hero is matter:
  - **Dominion orbs:** an Aria boss soul lingers until Soma claims it.
  - **Hunter checks:** a Core-X lingers until Samus absorbs it.
  - Data rooms are Samus's.
  - Hammer's shop is Soma's.
  - Ladder and ledge rooms are Samus's.
- **Rift pairs (S1):** a switch in one world flips a hatch or door flag in the other, for example a Clock Tower switch that opens a Habitation Deck seal. Positioning makes these sing: flip, swap, and the partner is already standing at the opened hatch.
- **Rested EXP:** a share of Samus's kills goes to Soma.
- Kindred twins are optional.

**Win condition: Both Shadows.** Each hero's own heart: Soma's Graham, Julius and Chaos, and Samus's SA-X and Omega, in either order.
- **Rendezvous (option):** both final hits must land within 30 minutes of in-game time. This rewards setting both heroes up before committing.
- **Team Relay (option, two players):** one player owns each hero. At S1 this is hot-seat on one cart, passing the console at each swap. Later it can run as two instances over an AP-style bridge.

**Seed length.** Race pace 1:50-2:20 and casual 3.5-5 h at default. Duo Sprint: 60-75 minutes on a reduced world (castle up to the Clock Tower; Main Deck plus Sectors 1, 2 and 4).

**Narrated example (default preset, at S3).**
- **0:00** Soma in the Castle Corridor; Samus parked at the Main Deck Concourse save station *(candidate)*.
- **0:08** Soma finds "SAMUS: Missile Data". **Swap:** fade, and Samus is on the Main Deck. Arachnus-X: the Core-X gives Malphas to the team. Soma's soul list updates while he stands in the Castle Corridor.
- **0:20** Samus takes the SRX elevator and the SRX tube into the Dance Hall. She parks at the Dance Hall's east entrance; swapping later resumes her there. Swap to Soma: he is still in the Castle Corridor, now with Malphas. He climbs to the Chapel: Manticore, and the Dominion orb gives the Manticore rush soul.
- **0:45 The positional play.** Soma finds L2 in the Study, and the world graph shows the Clock Tower's link into PYR behind a L2 hatch. Samus is parked in the Dance Hall, two areas from the Clock Tower; Soma is one area away. Soma walks to the PYR side hatch: he is in PYR, alone, without Varia, and burning. Swap. Samus walks the Dance Hall to the Clock Tower and goes through the hatch with Varia from a TRO tank. Two heroes, two halves of one route.
- **1:20** The Clock Tower Rift switch (Soma) opens the Habitation Deck seal, where Samus is already parked. Swap; she walks straight in.
- **1:55** Both shadows stir. Soma on the Top Floor, Samus at the Operations Deck. Under Rendezvous, the player beats Graham and Chaos, swaps, and beats the SA-X and Omega 12 minutes later.

**At each stage.**
- **S1:** the two-anchor game on separate worlds: swap, pulls and Rift pairs. This is the cheapest way to give the lead "swap at any time" before any visiting hero exists. It is also the S1 milestone experiment in 2.6.
- **S2:** shared castle ground, Regroup, and Dominion orbs that matter.
- **S3:** full.

**Main risk.** The most tiring of the three, and the hardest to watch on stream: two positions, two inventories of verbs, Rift pairs, pulls. The generator is a two-agent search. It is tractable only because a parked hero moves solely when played or pulled, with no remote "call to me" teleport except Regroup, which requires both bodies on site.

Second risk: swap becomes free fast travel between two anchors. Answer: the anchors only move when walked. Third: the cross-engine park record must be exact for both games (last door entrance), and must be tested in every boundary room.

The panel recommends it as a **mode, not the flagship**.

---

## 4. Comparison

| | 1. Two Hearts, One World | 2. Crossfade Seals | 3. Separate Paths |
|---|---|---|---|
| Core question each minute | "Which hero is right for this room, and which world do I push?" | "Which bosses, in which order, and which throne?" | "Where should each hero stand?" |
| Body model | One body, swap in place | One body, swap in place | Two bodies, swap jumps to the partner |
| Swap rule by default | S1 Bound; S2/S3 free in place | Same, with the lockout published in the ruleset | S1 swap-to-partner and pulls; S2 Regroup; S3 full |
| World | Mixed pool, discover-on-first-pass; Neighbours for seed 1 | Mixed pool, season map, all links known | Mixed pool, partner dot on the maps |
| Goal | Both hearts: Writ (tokens plus Fusion boss) and Metroids (some on Aria bosses) | 8 of 19 Seals (3 per world), then either heart | Both Shadows, each by its own hero; Rendezvous option |
| Length (race / casual) | 1:45-2:15 / 3-4 h | 60-85 min / 2-2.5 h | 1:50-2:20 / 3.5-5 h |
| Fun at S1 | High: an interleaved SMZ3 with better tools | High: race-complete | Medium: positional game across worlds |
| Gains most at | S2 | S3 (swap routing as race skill) | S2 and S3 |
| Tracker load | Medium, met by the world graph and tracker page | Low: one counter and the boss board | High |
| Community fit | Casual and weekend players; Aria fans who want "Long Night" | `aosr` and Fusion rando racers; weekly seeds | Puzzle routers, friend pairs |
| Engine beyond the shared core | Writ check widened to Fusion boss flags; Aria boss checks carrying Metroids; Finale Link | HUD Seal counter; boss board with reachability; par estimator; Lua bridge | Park records per hero; cross-engine resume; Rift flags; Regroup |
| Main risk | Mid-game drain and disorientation | Exploration feels secondary; combat fairness | Cognitive load; two-agent generator |
| Judges' source ranking | staged (1st, 1st, 2nd) + adventure | race (3rd, 3rd, 1st) + wildcard | duo (5th, 2nd, 4th) |

---

## 5. How the finalists coexist: one randomizer, one core, three modes

They are presets of one generator and one ROM. The lead's website hosts them as share-link presets in the AoSR2 option style.

**The shared core,** which every mode uses and which is built once:
1. **The joined world.** One graph per world, plus a connector pool with groups: `own` (within-game shuffle), `boundary` (may cross games) and `none` (fixed). Coupled two-way pairing, facing-compatible. `arrival_free`. A generic entrance-rando pass covers the boundary mix, Aria AreaRandom and MARS elevator and tube shuffle together, as the feasibility study recommends.
2. **The seamless crossing.** About one second of fade, a one-line banner, a handoff record, no menus.
3. **The swap engine.** In-place swap (per engine, as heroes become available), swap-to-parked-partner (reusing crossings), the Relay rule at crossings, the refusal and deferral rules, and the identity rules (2.5). The mode picks the rule.
4. **One team inventory** with owner-tagged pickups. Per-(hero, world) skill tables. Minors stay home by default.
5. **The shared block,** written on pickup: team items, counters (Seals, Infant Metroids, Writ ticks), boss bits, discovered links, park records, stage capability flags and the seed hash. It is kept at a fixed address for autotrackers whichever engine is running.
6. **Cross-world hints:** Navigation rooms talk about the castle; Ancient Books and Hammer talk about the station.
7. **Readability:** the world-graph pause page, the tracker page (the other hero's key items, counters and the Writ), the boss board with reachability markers, and both maps.
8. **Pacing:** the par estimator and time bands per preset, the sphere-width floor, the two-world sphere rule, quiet areas, warp to start in both games, and Recall.
9. **Goal plumbing:** one boss-kill counter feeding Seals, the Writ or Metroid tokens; MARS `RequiredMetroidCount`; the Graham check (equip or ownership or count); the Finale Link.

**Blessed presets** (at most five on the front page, everything else behind "advanced"):

| Preset | Finalist | Stage | Length |
|---|---|---|---|
| **Neighbours** (first seed) | 1, with the fixed 8-link layout, Tour helpers and Kindred twins on | S1 | 2-3 h casual |
| **Two Hearts** (flagship) | 1 | S1 | 1:45-2:15 race |
| **Crossfade** (weekly race) | 2 | S1 | 60-85 min |
| **Separate Paths** | 3 | S1 reduced, full at S3 | 1:50-2:20 |
| **Solo** (Lone Hunter) | 1 or 2 with one hero | Samus at S2; Soma at S3 | varies |

Advanced: Labyrinth, Twin Thrones, Seal Sprint, Full Seals, Dominion draft, Lockout, Team Relay, Bound, Tag at saves, Echo bosses, Writ by ownership, open finales, fillermix, crossover ratio, `visitorbosses`, enemy rando within each game (never across).

---

## 6. Design principles the panel converged on, and where it disagreed

### 6.1 Principles

1. **Each stage must be a complete game.** S1 ships with natives, the interleaved world and Bound swapping. Visiting heroes only add.
2. **Identity, not scarcity, keeps both heroes worth playing:** souls and EXP for Soma; Core-X, ladders and data rooms for Samus; typed gates; Home Finales.
3. **Keep each game's best moments intact:** Graham's soul check met by Soma; the Omega 1-energy and Ice Beam scene for Samus; Panther first; MARS's open station.
4. **Logic stays one graph per world,** with skills per (hero, world) and character flags only on differing edges. Free swap reduces to a union of skills at swap-safe nodes.
5. **Each world's hints point at the other,** so being stuck sends you across.
6. **Progression crosses; filler stays home.** A potion in a Fusion tank block is a letdown.
7. **No bad-ending traps or points of no return:** the Graham gate stays sealed until its condition is met; MARS removes the Navigation lockout; crossings and swaps are disabled during the escape; the Chaotic Realm is finale-only.
8. **Combined length is engineered, not hoped for:** a par estimator, time bands, sphere floors and a go-mode band in every preset.
9. **Read the state from the screen:** owner-tagged pickups, a world-graph page, one counter per goal, and a fixed RAM block for trackers.
10. **Options may only add routes.** Any spice (draft, echoes, twins) must leave the base placement beatable without it (wildcard's zero-draft principle).
11. **No cross-game enemies.** Enemy rando stays within each game.
12. **Death never loses cross-world progress:** the shared block is written on pickup, and death reloads the last real save room in either engine.

### 6.2 Genuine disagreements

| Topic | Positions | Panel ruling |
|---|---|---|
| **Swap cooldown** | Player judge: about 2 s cooldown. Realism judge: about 2 s in race. Community judge: no cooldown, because an invisible timer cannot be read. | A visible swap pip with about a 1 s refill, and the swirl animation as the real cost. Needs playtesting. |
| **Swapping during boss fights** | Player judge: allow it, that is the fun. Realism and community judges: refuse it in arenas. | Allowed except in scripted, native-only arenas (flagged per room). |
| **One body or two** | Duo and the realism judge saw value in parked partners. The player judge called them a different game, which conflicts with free swap. | One body as the default; two bodies as finalist 3. Open question 3. |
| **Race finale: both hearts or either** | The race proposal and community judge: both thrones then Omega. The player judge and wildcard: either heart. | Either heart for Crossfade; Twin Thrones as a variant. |
| **Link visibility** | Adventure: discover on first pass. Community judge: in a race, hidden links make the map a tracker chore. | Discover for the flagship; Known for race and the season map. |
| **Live Board / quiet areas** | Race: 9 of 18 areas live. Player and community judges: hand-holding for Aria veterans, so name quiet areas instead. | Quiet areas as a setting, on in Crossfade, off in the flagship. |
| **Echo pairs / Kindred twins** | Staged and duo: they simplify logic and onboarding. Player judge: under free swap they erase identity. | Off by default; on in Neighbours ("Simple Keys"). |
| **Dracula souls: equipped or owned** | Staged: keep the vanilla equip check (Soma is home hero). Adventure: ownership flag. Race and wildcard: replace with a count. | Equip check in Two Hearts (Home Finales); ownership as an option; count in Crossfade. The lead's community should decide (question 5). |
| **Crossing rooms enemy-free** | Staged and realism: the handoff autosave must never save into a fight. Player judge: impossible when every boundary is a crossing. | Separate the live handoff from the checkpoint. A crossing is not a save, so rooms need not be enemy-free; saves sit within about 2 rooms. |
| **Season map** | Community judge: a month-long fixed layout helps learning. The other judges were silent. | Adopted for Crossfade only. |
| **Draft value** | Wildcard: the core hook. Every judge: novelty with engineering cost and a duplicate-item problem. | Optional weekly spice, with no progression duplicates. |

---

## 7. What the recommended loop demands from the engine (for the architects)

Ordered roughly by when it is needed.

**S1: world and crossings**
1. **Seamless crossings.** A warm reboot with an SRAM handoff record, at most about 1 s from fade-out to control. No title screen, logo, save prompt or menu. Stop the outgoing MP2K driver; start the new music on arrival. A one-line banner drawn during the fade.
2. **A connector pool beyond the vanilla doors.**
   - Aria: 16 sector-boundary links (32 left/right records) via the door struct (`+00` destination room pointer, `+0A/+0C` offsets).
   - Fusion: 17 area connections (34 records: 6 horizontal tubes, the rest vertical elevators) via MARS `VariableConnections`, `elevator_connections` and `sector_shortcuts`.
   - **6-10 added Fusion side hatches** at sector edges (room edits) to balance horizontal ends.
   - Exclude the 33 `LOAD_EVENT_BASED_ROOM` doors.
   - Added save points where a boundary lacks one within about 2 rooms.
3. **A shared block (about 6 KiB in 32 KiB SRAM once Fusion is trimmed to two slots).** It holds team inventory, counters, boss bits, discovered links, park records (two heroes), stage capability flags and the seed hash. It is written on pickup. **The live handoff and the last checkpoint are separate copies.** It sits at a fixed RAM address in both engines for PopTracker and Lua.
4. **Cross-game pickups:** a new Aria item type with Fusion icons; new MARS `Upgrade_*` IDs with soul and Aria icons; owner-tagged text.
5. **Goal plumbing:**
   - Aria boss-kill checks hooked on the defeated flags (`0x0200037E`, inferred).
   - One boss counter feeding MARS `RequiredMetroidCount`.
   - The Graham check (`0x080D4C98`/`0x080D4CF0` region) widened to read Fusion boss flags (Writ), ownership flags or a count.
   - A Finale Link warp replacing the first credits trigger.
6. **Pause pages in both engines:** the world graph (links, destination names, lock colours, partner dot), the tracker page and the boss board with reachability markers. The board's markers need a compact per-boss requirement table in ROM.
7. **Hints:** MARS `navigation_text`; Ancient Book and Hammer strings.
8. **Stage gating.** Every seed records the capabilities it was generated for, and a build refuses a seed that needs S3 swaps on an S2 ROM.
9. **Generator:**
   - one graph per world;
   - per-(hero, world) skill tables;
   - swap-safe node tags;
   - a single-agent union search, plus a two-agent mode for Separate Paths;
   - `arrival_free`;
   - sphere-width floor, two-world sphere rule and go-mode band;
   - par estimator;
   - quiet areas;
   - season-map support (fixed layout, new fill).

**S1.5: swap plumbing that needs no visiting hero**

10. **Swap to the parked partner across engines** (Separate Paths and the "Call partner" experiment): the crossing switch, aimed at a stored (game, room, door entrance) park record per hero. The outgoing hero is parked at the entrance of the last door they came through, never mid-room, so no arbitrary state capture is needed.
11. **Input audit and swap binding.** Report 00 lists the conflicts:
    - Aria: L is backdash and Hippogryph, R is guardian, L+Select is the Fuse `telestart`.
    - Fusion: R is missiles; its L and Select use are not researched.

    Ship a pause-menu "Swap" entry as the guaranteed fallback, and pick a chord only after the audit.

**S2: Samus in the castle (one-body swap in Aria)**

12. **In-engine player-object swap.**
    - Samus through the Julius slot (`0x084F10AC`/`0x084F10B4`, `JuliusMode` `0x02013266`), with all 32+ Julius branch sites audited.
    - OBJ VRAM slot F/E reload, and about 2 extra slots for Samus.
    - Palette rows, and a HUD swap (Aria HP/MP at `0x0201327A` against Samus's energy, missiles and PBs).
    - Swirl animation of about 20 frames, and the swap pip.
13. **Swap predicates:**
    - grounded or swimming (deferral queue);
    - incoming hitbox clearance (Samus standing 31x15 px, morph 15x16 px; Soma's to be measured);
    - room flags for no-swap and native-only arenas;
    - not in a transition, cutscene, escape or the Chaotic Realm.

    On swap: drop momentum, clear shinespark charge, grant no i-frames, keep separate health pools.
14. **Identity hooks in Aria:**
    - Soul orbs linger when Samus kills (a soul-orb entity that only Soma collects).
    - EXP from Samus's kills is routed to Soma.
    - Soul statues, Hammer's shop and the Graham home door auto-swap to Soma.
    - Galamoth as a team flag for Chronomage.
    - The waterfall accepts Speed Booster or Screw Attack.
    - Samus's weapons are mapped to Aria elements and breakables.
15. **Difficulty in an interleaved world.**
    - A per-area difficulty tier, written by the generator from logical depth, applied as an HP and damage multiplier at enemy spawn in both engines. Otherwise a Castle Corridor tube into ARC is a death trap.
    - Per-hero damage conversion for the 10x gap.
    - Dominance-floor writes (level floor, max energy).
    - Shared vitality writes.

**S3: Soma on the station (one-body swap in Fusion)**

16. **Soma's player object in Fusion with a soul subset:** the movement souls, a few bullet, guardian and enchant souls, and an ice bullet for freeze.
17. **Attack class to `WEAKNESS_*` mapping:**
    - melee → beam
    - bullet → missile
    - high-MP bullet → super
    - AoE guardian → PB
    - Panther or rush → speed/screw
    - ice → freeze
18. **Slide or bat passing morph tunnels** (clearance to be measured), and **ladder and ledge rooms tagged Samus-only** in logic rather than edited.
19. **EXP from Fusion enemies; Varia and Gravity shared** for hazards; **lingering Core-X** when Soma kills an allowlisted boss (Arachnus-X, Serris-X, Yakuza-X, Nettori-X, Ridley-X).
20. **Automated sweeps** with the libmgba harness over every boundary arrival and every swap-safe node, before visiting logic moves from out-of-logic to in-logic.

---

## 8. Questions for the lead, ranked

Each question is a real choice. The panel's leaning is given last.

1. **The default swap rule for the flagship and race presets.**
   - (a) Free swap in place, with the refusal and deferral rules and a visible swap pip of about 1 s.
   - (b) Free swap with a longer cooldown (2-5 s).
   - (c) Swap only at places (save rooms, Navigation rooms).
   - (d) Bound (the world decides) everywhere.
   - (e) Different per mode.

   *Leaning: (a) as default, (e) for the option set. Bound stays forever as an option. Places only as a race challenge.*

2. **What the earliest milestone does about characters, before either visiting hero exists.**
   - (a) **Bound plus the Relay rule**: the crossing changes the hero. Simplest; the loop is already fun.
   - (b) (a) plus a pause **"Call partner"** that jumps to the other hero at the last door they came through in their own world. It is cheap because it reuses the crossing switch, and it gives "swap at any time" at S1. But it introduces two-body semantics and a two-anchor fast-travel network.
   - (c) Hold any public seed until Samus can visit the castle (S2), so the first impression already includes free swapping.

   *Leaning: (a) for the first playable, then (b) as an internal experiment straight after. It costs little, and it answers question 3 with real play rather than argument.*

3. **One body or two bodies as the long-term default.**
   - (a) One body, swap in place (Portrait of Ruin).
   - (b) Two bodies, swap jumps to the parked partner (Separate Paths).
   - (c) Both as modes, one of them default.

   *Leaning: (c) with one body as default. It is easier to read, easier to stream, and easier for the generator.*

4. **Default goal.**
   - (a) Two Hearts: both finales, Writ with Fusion bosses, Metroids on Aria bosses.
   - (b) Seals: a boss count, then either heart.
   - (c) Either heart with a token hunt.

   *Leaning: (a) for the flagship, (b) as the weekly race. Your racetime community may prefer (b) as the face of the project; that is your call.*

5. **Graham's gate under free swap.**
   - (a) Home Finales with the vanilla equip check (Soma must meet Graham with the three Dracula souls equipped; the home door auto-swaps).
   - (b) Ownership flags (any hero can carry the tokens; Samus may fight Graham).
   - (c) A count (Seals or objectives).

   *Leaning: (a) in Two Hearts, (c) in Crossfade, (b) as the "open finales" option. You know whether the `aosr` community values the equip puzzle.*

6. **Swapping during boss fights.**
   - (a) Allowed everywhere except scripted, native-only arenas.
   - (b) Never in any boss arena.
   - (c) Always.

   *Leaning: (a).*

7. **How mixed the world is by default, and how it is learned.**
   - (a) Full mixed boundary pool from day one, with a Neighbours fixed layout for first seeds.
   - (b) A season map (a month-fixed layout) as the default for every preset.
   - (c) Fixed thematic layout by default, with mixing as an option.

   Related: approve a budget of about 6-10 added Fusion side hatches so that tubes are not the only horizontal Fusion ends.

   *Leaning: (a) for the flagship, (b) for Crossfade. (c) contradicts your direction and is offered only as Neighbours.*

8. **Swap input.**
   - (a) A dedicated chord, chosen after an input audit of both engines (Select+R was suggested; L is taken in Aria).
   - (b) Pause-menu entry only.
   - (c) Both.

   *Leaning: (c), with the chord remappable.*

9. **Link visibility.**
   - (a) Discover on first pass.
   - (b) All known at start.
   - (c) Hidden.

   *Leaning: (a) flagship, (b) race, (c) option.*

10. **Difficulty in an interleaved world.**
    - (a) Scale enemies per area by logical depth (both engines).
    - (b) Keep native enemy strength and let logic avoid deep areas early.
    - (c) Both, as an option.

    *Leaning: (a) default. Otherwise the first ARC or Forbidden Area arrival decides the seed.*

11. **Minors.**
    - (a) Stay home: tanks on the station, treasure in the castle.
    - (b) Mixed.

    *Leaning: (a).*

12. **Length targets for your site's presets.**
    - (a) The bands proposed here: flagship 1:45-2:15, race 60-85 minutes.
    - (b) Tighter: flagship under 1:45, race 50-70 minutes.

    *Leaning: (a), recalibrated after the first ten community races.*

13. **Which visiting hero comes first.**
    - (a) Samus in the castle first (frame order; better documented: the Fusion decomp plus the Julius slot).
    - (b) Soma on the station first.

    *Leaning: (a). Report 00 calls the Soma port the larger, less documented half.*
