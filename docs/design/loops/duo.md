# Duo Relay: a two-heroes gameplay loop for the Fusion x Aria randomizer

Design proposal, bootstrap phase. Lens: two-heroes mechanics.
Read with: `docs/research/08`, `05`, `04`, `02`, `11`, `00`.

Stage tags used throughout:
- **[S1]**: natives only (Samus on the station, Soma in the castle), portals and cross-game items.
- **[S2]**: Samus can visit the castle.
- **[S3]**: Soma can visit the station.

A tag gives the first stage at which an element can ship.

---

## 1. Pitch, and who it is for

**Duo Relay** is a randomizer in which you run a two-person rescue team, not two games stapled together. Samus and Soma each have a **parked position**, their own inventory, and things only they can do. The question you answer every ten minutes is *"who goes where next?"*

- **Relay** at any save room or Save Station hands control to the partner, who picks up exactly where you parked them.
- **Portal doors** do something different: they pull the partner to the far side of the portal, so they double as fast travel for the other hero.
- Items you find for the partner are sent to them. Some places only one hero can claim, and a few switches in one world open seals in the other.

At stage 1 this already plays as a tag-team: two parked heroes, a hand-off economy and cross-world switches. At stage 2 the castle becomes ground both heroes share. At stage 3 every room on both sides is a choice between the two heroes.

**Who it is for:**
- **AoSR racers** who want a two-hour format that still feels like Aria. The castle half keeps Fuse-style area rando, Panther-first and Graham objectives.
- **Fusion MARS and Randovania players** who want their open-world station to matter in a bigger route.
- **Pairs of friends.** The design has a native two-player mode (one player per hero) that needs no extra engine work beyond stage 1.

It is not aimed at players who want SMZ3's "two worlds, one inventory, back-and-forth" loop. That exists, and this design deliberately goes further.

---

## 2. The loop

### 2.1 Minute to minute

You play one hero at a time, as a normal Metroid or Castlevania. The minute-to-minute play is native and unchanged: shooting Zebesians, slashing Bone Pillars, breaking walls, killing bosses. On top of that, every pickup falls into one of three kinds:

| Pickup icon | Meaning | What you do with it |
|---|---|---|
| Own item (soul icon for Soma, Fusion tank/upgrade icon for Samus) | Yours, now | Use it |
| **Partner parcel** (MARS `SAMUS_HEAD` sprite in the castle; a Soma-portrait icon on the station) | Sent to the partner at once. The fade card shows it | Note that the partner can now do something new |
| **Team item** (keycards, Ancient Books, Infant Metroids, Rift keys) | Shared by both heroes | Counts for both |

### 2.2 Every 5 to 15 minutes: the relay decision

When a run of checks dries up, or a parcel just made the partner stronger, you answer three questions:

1. **Who next?** Each hero's open checks are counted on the relay card (see 3.4), so this is a choice, not guesswork.
2. **Relay or portal?**
   - Relay at the nearest save room: the partner resumes where they were parked.
   - Walk to a portal: the partner reappears at that portal's far side, possibly much closer to their new checks.

   This "pull" is the main spatial decision at stage 1. For example: *"Soma can reach the Floating Garden portal in two minutes, and its far side is Sector 2 TRO, right next to the hatch Samus's new L1 keycard opens. Pull her there instead of relaying her back to Sector 5."*
3. **Which hero spends the time?**
   - At [S2] the castle is open to both heroes. Samus with Space Jump clears a vertical area fast, but she cannot claim **Dominion** checks (see 3.3).
   - Soma claims Dominion checks, but needs Hippogryph to climb.

### 2.3 Hour to hour

| Phase | Time (Standard preset, race pace) | What happens |
|---|---|---|
| Opening | 0:00-0:20 | Both heroes sweep their start areas: the Castle Corridor and the Main Deck. The **first hand-off** is guaranteed, which teaches the loop: an early parcel each way within sphere 1 (see 5.4) |
| Fan-out | 0:20-1:10 | Portals open more starting points. Keycards and movement souls arrive. Rift pairs give the first "flip a switch here, a seal opens there" moments. Relays come every 8-12 minutes |
| Convergence | 1:10-1:40 | Infant Metroids and Graham objectives accumulate on both sides. The last movement upgrades are mostly parcels. Go mode is announced |
| Two finales | 1:40-2:05 | Two final routes, played in either order, possibly interleaved: SA-X and Omega Metroid on the station; Graham, Julius and Chaos in the castle. Credits roll when the second final boss falls |

### 2.4 Narrated example seed (Duo Standard, stage 1)

Settings: start as Soma. Six fixed portals. Relay at save rooms. Instant delivery. Three Rift pairs. 6 of 10 Infant Metroids required. Graham objectives = 3 (Fuse `SoulBossObjectives` style, with station bosses allowed). Aria area rando off, Fusion elevator shuffle off.

**0:00. Name entry.**
- Soma starts in the Castle Corridor with a random red soul.
- The relay card shows Samus parked at the Main Deck Save Station by the first Navigation Room, holding 99 energy and no missiles.
- `panther=FirstAlways` is kept: Black Panther is in the Castle Corridor.

**0:03. First hand-off.**
- Soma takes a candle-room pickup with the Samus-helmet icon: **Missile Data, sent to Samus**.
- A few rooms later he gets Black Panther.
- Spoiler-free reasoning: Samus can now open Missile blocks and fight Arachnus-X. Soma has nothing else open without Malphas or a slide.

**0:07. First relay.**
- At the second Castle Corridor save room Soma relays.
- Fade, about one second, then the relay card, then Samus at the Main Deck station.

**0:08-0:22. Samus on the Main Deck.**
- She cracks Arachnus's shell with missiles. The major location gives **Malphas, sent to Soma**.
- The Main Deck data room gives **Morph Ball** (hers).
- She rides the elevator to Sector 1 SRX and kills Charge Core-X. The reward is **Infant Metroid 1/6** (team).
- Sector 2's L1 hatch blocks her. The relay card shows Soma with 7 open checks and Samus with 1.

**0:22. Relay or portal?**
- Samus is in Sector 1, far from the Main Deck "Front Gate" portal. She relays at the SRX Save Station, and Soma resumes in the Castle Corridor.

**0:23-0:48. Soma's Chapel and Study run.**
- With Malphas he does the Chapel and kills Manticore. The Aria boss check gives **Security Keycard L1** (team).
- In the Study he finds **Rift Key A**. The relay card names its seal: "Rift A seal: Sector 3 PYR, Super Missile data branch".
- He kills Great Armor (the check gives Skeleton Blaze), then finds **Speed Booster, sent to Samus**, under the Study's breakable floor.
- Now the pull decision. Samus is parked in Sector 1, but her new targets (the L1 hatch and the Speed Booster blocks in Sector 2) are in TRO. The Floating Garden portal ("Greenhouse") lands next to the TRO Save Station. The Garden is out of Soma's reach (it needs Hippogryph or Undine + Malphas).
- Soma relays instead, and Samus walks over herself.

**0:48-1:05. Samus in TRO and AQA.**
- L1 opens TRO. She kills Zazabi; the check gives **Hippogryph, sent to Soma**.
- Speed Booster opens a TRO shortcut to the AQA elevator.
- In Sector 4 she kills Serris (Infant Metroid 2/6) and picks up **Undine, sent to Soma**.
- She is now near the AQA end of the "Floodgate" portal. She walks through it on purpose: Soma is pulled to the dry ledge of the Underground Reservoir, on the far side of the Reservoir's Skula pit. Soma has Undine but not Skula, and the Reservoir's surface items are in reach.

**1:05-1:30. Soma, from the Reservoir up.**
- Soma sweeps the Reservoir surface and finds **Varia Suit, sent to Samus**.
- He enters the Clock Tower with Hippogryph and kills Death; the Aria boss check gives Infant Metroid 3/6.
- Flipping the Clock Tower Rift switch opens the seal on the Habitation Deck's animals branch on the station.
- Graham objectives: 1/3 (Death).

**1:30. Go mode approaches.**
- Samus relays in. With Varia she does PYR, uses Rift Key A's opened seal and kills B.O.X. That gives Graham objective 2/3: a station boss counts.
- Then ARC, where Nightmare gives Infant Metroid 4/6.
- Soma's Top Floor run gives Metroids 5 and 6, plus the third Dracula soul. One of the three Dracula souls had been a parcel from Samus's Sector 6 run.
- The relay card turns gold: **"Both shadows stir"**. The Operations Deck hatch to SA-X and the Graham door are now both open.

**1:42-1:58. Station finale.**
- Samus has 1,400 energy and Plasma. She beats SA-X, then the Omega Metroid in the Docking Bay.
- There are no credits yet. A card reads "One shadow remains", and the game returns her to the Main Deck station.
- She relays out. Relays and portals are disabled only during the escape timer.

**1:58-2:12. Castle finale.**
- Soma, with the three Dracula souls equipped, beats Graham, then Julius, then Chaos.
- Credits play both games' endings in sequence. Timing stops on the final hit on Chaos's core, matching the AoSR racetime convention for the last finale.

**The same seed at [S2].**
- At 0:48 the pull decision changes. Samus can now *walk* through the Greenhouse portal herself into the Floating Garden.
- She clears it with Hi-Jump and wall jumps. The Garden's 6 open checks are hers to take, but the Garden's boss-soul (Dominion) check stays a glowing orb until Soma comes.
- The castle has turned into a two-hero puzzle.

---

## 3. Character rules

### 3.1 Who plays where

| Stage | Samus | Soma |
|---|---|---|
| [S1] | Station only | Castle only |
| [S2] | Station **and castle** | Castle only |
| [S3] | Both | Both |

The game only ever runs one hero. The other hero is **parked**: a stored (game, room, door or save point) plus their state, held in the shared SRAM block. Report 00 estimates about 6 KiB free once the Fusion slots are trimmed.

### 3.2 When and how the hero changes

There are three triggers. All three are the same warm-reboot game switch the technical frame describes (report 00 finding 3).

1. **Relay** [S1]: at any Aria save room or Fusion Save Station, from the save menu ("Save / Relay").
   - The current hero saves and is parked there.
   - The partner loads at their own parked position, which is always a save point or a portal landing.
   - Cost: about one second plus the relay card.
2. **Portal pull** [S1]: walking through a portal door.
   - At [S1] a native can never cross, so the portal swaps you to the partner and **moves the partner to the far side**.
   - The far side is always next to a save point, which is a hard placement rule (section 4).
   - The partner's old park position is replaced.
3. **Portal walk** [S2]/[S3]: a hero who can visit walks through as themselves.
   - From [S2], Samus walking into a castle portal arrives in the castle herself.
   - At [S3] both heroes can. Holding **L while entering** turns a walk into a pull, which sends the partner instead.
   - Default: walk if the current hero can visit, pull otherwise. That way stage 1 muscle memory still works.

Optional, later: **Relay anywhere** (pause menu, any room). This needs mid-room state capture, which the frame calls "harder but not excluded". It is kept as an option, never the default. Parking only at save points is also what prevents parked-hero softlocks (section 10).

**Disabled during:** Fusion's escape timer (MARS `open-escape.s`), Aria boss fights, and the Chaotic Realm.

### 3.3 What each hero can do that the other cannot

These **signature places** are what make "who goes where" a real decision.

| Signature | Who | Where | Stage it starts to matter |
|---|---|---|---|
| **Dominion** checks: the soul of an Aria boss is claimed by touching its lingering soul orb | Soma | One added check per soul-bearing Aria boss: Creaking Skull, Manticore, Great Armor, Big Golem, Headhunter, Death, Legion, Balore (8 checks, bringing Aria to 118 + 8 = 126 locations) | [S2]. At S1 they are just boss checks |
| **Hunter** checks: a Core-X must be absorbed | Samus | The 11 Fusion boss majors (Arachnus, Charge Core-X, Zazabi, Serris, Mega Core-X/B.O.X., Wide Core-X, Yakuza, Nettori, Nightmare, Wave Core-X/B.O.X. 2, Ridley) | [S3]: if Soma kills Nettori, the Core-X lingers until Samus comes. Option "Dominance over X": Soma may absorb it |
| **Data Rooms** (download needs a Federation suit) | Samus | The 6 MARS data rooms | [S3] |
| **Enemy soul drops** | Soma | Every Aria enemy, and at [S3] Fusion enemies given a soul | [S2]: Samus kills give EXP-less drops only |
| **Hammer's shop** | Soma | Castle entrance (AoSR convention) | [S2] |
| **Graham's three-soul check** | Soma | Top Floor | Always. The castle finale is Soma's |
| **SA-X confrontation** | Samus | Operations Deck | Always, unless the "Mirror Shadows" goal is chosen [S3] |
| **Hunter ground**: rooms whose only route is a vertical ladder, a horizontal ladder or a ledge grab | Samus | Per-room flag in the Fusion logic. Candidates to check include ladder shafts on the Main Deck and in TRO; Subzero Containment (ARC) was already remodelled by MARS | [S3]: logic forbids Soma, or the "room edits" option turns ladders into platforms |
| **Rush ground**: the waterfall into the Forbidden Area | Soma, or Samus with Speed Booster/Screw once custom waterfall collision exists | Underground Reservoir | [S2] |

### 3.4 What each hero keeps and shares

- **Per hero** (never shared):
  - Position.
  - Health and ammo: Samus's energy, missiles and PBs; Soma's HP, MP, level and EXP.
  - Movement abilities, beams and suits (Samus); souls, weapons, armour and gold (Soma).
- **Team** (one copy, both use):
  - Security Keycards L1-L4 (Randovania/MARS model: split levels, so L3 does not imply L1).
  - Ancient Books 1-3, the Skull Key, and Castle Map/Station map data.
  - Infant Metroids (the hunt token) and Rift Keys.
  - Boss-kill flags, which count as Graham objectives.
- **The relay card.** This is the full-screen card shown during the about-one-second fade, cheap to build because the screen is blank anyway [S1]. It shows:
  - The partner's portrait and park location: area name plus a minimap dot.
  - The partner's key inventory: 12 icons.
  - Parcels received since the partner last played.
  - "Open checks in logic" counts for each hero. This is a generator-side hint written into the seed per sphere; it is optional, and off in race presets other than Standard.

  The card is this design's answer to the SMZ3 "tracker is virtually requisite" complaint (report 05).

---

## 4. World connection

### 4.1 Portals

**Default: six fixed, two-way, thematic portals.** The count is set between SMZ3's four and the "too few crossover points" failure OoTMM hit. Each portal is an ordinary-looking door.

Placement rules:
- Each side lands within one room of a save point, so relays are always possible after a pull.
- No side is behind a point of no return.
- No portal sits in a boss antechamber.

| Name | Castle side (candidate) | Station side (candidate) | Theme | Notes |
|---|---|---|---|---|
| Front Gate | Castle Corridor, a door next to the second save room east of the start | Main Deck, the door by the first Navigation Room and Save Station | Both games' first hub | No requirements on either side, so it is in sphere 0 for both heroes |
| Greenhouse | Floating Garden, its save-room door | Sector 2 TRO, the door at the Save Station near the elevator | Garden and jungle | The castle side is mid-game (Undine + Malphas or Hippogryph) |
| Floodgate | Underground Reservoir, the dry upper ledge near its save room (not below the Skula pit) | Sector 4 AQA, the Save Station by the elevator | Water and water | Lets a pull bypass the Reservoir pit softlock listed in Fuse's notes |
| Hearth | Inner Quarters, its save-room door | Main Deck, Habitation Deck | Living quarters | Pairs with the Habitation Deck "Animals" console (MARS story flag) as a Rift switch candidate |
| Furnace | Clock Tower, its lower save room | Sector 3 PYR, the Save Station near the Boiler | Machinery and heat | Landing in PYR without Varia is legal but painful; logic counts heat damage only at the trick tier |
| Sanctum | Forbidden Area, behind the waterfall | Restricted Zone (Restricted Lab) | Forbidden and restricted | Late portal. Both sides need late gates (rush plus Skula/Undine/Malphas; L4 or Restricted access) |

**Candidate pool for shuffling** (10 pairs). The six above plus:
- Chapel and Sector 1 SRX ("old world").
- The Arena and Sector 6 NOC ("night").
- Dance Hall and Sector 5 ARC.
- Top Floor and the Operations Deck ("crown"). This one stays sealed until go mode and serves as a finale shortcut.

The candidate rooms above are named by area and landmark. Exact door records must be chosen against Fuse's 34-entry area door table (report 11 §2.5) and the Randovania Fusion dock list, keeping the "next to a save point" rule.

**Options:**
- `portals = FixedSix` (default) / `ShuffledEnds` (endpoints drawn from the candidate pool per side) / `Count 3-8`.
- `portalDirection = TwoWay` (default) / `Decoupled` (one-way, OoTMM `erDecoupled` style).
- `portalVisibility = Marked` (default: a faint glyph on the door frame, plus a minimap icon once seen) / `Hidden` (any door could be one, for door-rando enthusiasts).

### 4.2 In-game area and door randomization

All of these are optional and off in Standard:
- **Castle:** Fuse-style `AreaRandom` / `AreaRandomLite` and `Dead-endShuffle` boss shuffle, reimplemented in our generator (report 11 says to reuse knowledge, not code). Portal castle sides then move with their area.
- **Station:**
  - MARS `elevator_connections` and `sector_shortcuts` (tube shuffle). Both exist in the schema; Randovania does not emit them, but the AP world does.
  - Door-lock rando: MARS `door_locks`.
- **Cross mode** (`crossER = Off / Areas`): castle area transitions and station elevator tops are pooled, so an Aria area exit can lead to a sector elevator. This is a late option. It needs every pooled endpoint to sit next to a save point (relay rule) or to carry one added save point.

---

## 5. Item pool and item model

### 5.1 What is shuffled

- **Station, 126 locations** (MARS: 23 majors, 103 minors). Pool:
  - 18 abilities and 4 keycards.
  - Tanks: AP defaults are 48 Missile, 20 Energy and 36 PB.
  - 10 Infant Metroids, replacing minors.
- **Castle, 126 locations**: Fuse's 118 plus the 8 added boss checks. Pool:
  - 18 progression tokens (Fuse model), plus weapons, armour, consumables, gold and decoy souls (Fuse tiers).
  - Enemy soul drops shuffled as in Fuse (`souldrop`), outside the location count.
- **Duo-only items:**
  - 3 Rift Keys.
  - The relay-card "Partner Map" (reveals the partner's minimap).
  - Optional "Kindred" twins (5.3).
- **Total: 252 locations.** Filler is trimmed so that progression density per world stays close to each base randomizer:
  - About 40 of the 104 Fusion tanks become Aria treasure or Aria filler.
  - About 40 Aria filler items become Fusion tanks.

  This keeps each hero's "item for me" rate near 60-70% in their own world.

### 5.2 Cross-game placement rules

| Rule | Default | Why |
|---|---|---|
| Any item may be placed in either world | On | Parcels are the core coupling |
| Share of each hero's progression placed in the other world | 30-50% (`crossShare`, default 40%) | Below 30% the heroes hardly interact. Above 50% every pickup is a parcel and it feels like playing for someone else |
| Both heroes' first progression item is a parcel found in sphere 1 | On (the "first hand-off") | Teaches the loop in the first 10 minutes |
| A hero's progression item is never in their own sphere 0 if a portal pull could reach it more cheaply | Soft weight | Encourages pulls over relays early |
| Team items (keycards, books, Metroids) | Free | They help both |
| Dominion and Hunter checks may hold anything | Yes | Their lock is on *claiming*, not on contents |
| Dracula souls | Exactly 1 of 3 placed on the station | One finale ingredient is always a parcel |

### 5.3 What an item means to each hero

| Item | Samus | Soma | Stage notes |
|---|---|---|---|
| Fusion ability (Morph, Hi-Jump, Speed, Space, Screw, beams, missile data, suits) | The ability | A parcel. With **Kindred** on, it also unlocks the twin soul effect at [S3] | |
| Missile / Energy / PB Tank | +5 / +100 / +PB | Nothing. With **Bond** on, Energy gives an HP Max Up and Missile gives an MP Max Up | Bond is the OoTMM `sharedHealth` idea, mapped to "secondary-weapon ammo = MP" |
| HP / MP Max Up | Nothing (Bond: +50 energy / +5 missiles) | The upgrade | |
| Soul (red/blue/yellow/grey) | Parcel. Never usable by Samus | The soul | |
| Weapon / armour / accessory / gold | Parcel | The item | Aria gear stays Soma's |
| Keycard L1-L4 | Opens hatches | Opens hatches at [S3] | Team |
| Infant Metroid, Ancient Book, Skull Key, Rift Key | Team | Team | |

**Kindred twins** (option, default off; on in the "Castle Duet" and "Crossed Wires" presets). One pickup grants both halves:

| Fusion | Aria | Shared gate meaning (logic skill) |
|---|---|---|
| Hi-Jump | Hippogryph | `high` |
| Space Jump | Giant Bat | `fly` |
| Speed Booster | Black Panther | `dash` / speed blocks |
| Screw Attack | Rush soul (Devil/Curly/Manticore) | `rush` / screw blocks / waterfall |
| Morph Ball | Skeleton Blaze | `low` (tunnels, slide gaps) |
| Gravity Suit | Skula | `swim` |

Malphas, Undine, Kicker Skeleton, Galamoth, Flying Armor, Backdash and Bombs stay single-owner. Kindred halves the number of movement items to find. It also makes [S2] and [S3] logic simpler, because each visiting hero gets their equivalent of a gate at the same time (the report 08 §4a/4b tables).

### 5.4 Early-game guarantees

- Sphere 0 for each hero holds at least 4 checks, and the Front Gate portal is open from both sides.
- `panther = FirstAlways` (AoSR convention), and Missile Data or Morph within the first 8 Samus checks (the SMZ3 "Early Morph" lesson).
- The first hand-off, both ways, is in sphere 1.
- Samus starts with 2 E-tanks' worth of Energy in Standard. Station combat without tanks plus portal pulls into PYR or ARC is the classic early-death trap.

---

## 6. Progression and pacing

**How the seed opens.** Reachability is a two-agent search. Each hero's reachable set grows from their start, from every save point they have reached, and from the far side of every portal whose near side the *other* hero can reach. That last coupling is the heart of the design:
- Soma's Hippogryph makes the Greenhouse portal reachable, which makes TRO a starting point for Samus.
- Samus's L2 makes the Furnace portal reachable, which drops Soma in the Clock Tower without having climbed there.

Portals are level design for the *partner* (SMZ3 "portal shortcuts", report 05 §5).

**Logic data model.**
- Fuse's items, then skills, then edges abstraction (report 11 §4.5), with **one skill table per (hero, world)**:
  - [S1]: Samus@Station (Randovania DB), Soma@Castle (our re-derived Aria graph).
  - [S2] adds Samus@Castle, built from report 08 §4a: Space Jump gives `fly`/`hippogryph`, Morph gives `slide` (pending the 32 px collision check), Gravity gives `skula`, Speed/Screw give `rush`.
  - [S3] adds Soma@Station (report 08 §4b) and the Hunter-ground flag.
- Edges carry an optional `hero:` field for signature places.

**Avoiding stuck stretches.**
1. **Sphere balance** (generator constraint, on by default). In every sphere, at least one hero has 3 or more new reachable checks, and neither hero is left with 0 checks for two spheres in a row. If both heroes are stuck, the fill is rejected.
2. **Cross-world hints.**
   - MARS navigation terminals can hold custom text. In Duo Relay they hint **Soma's** items ("Hippogryph rests beneath the Clock Tower").
   - Aria's Ancient Book pickups and the Hammer dialogue hint **Samus's** items.

   Each world's hint sources talk about the other hero, so hint-hunting is itself a reason to relay.
3. **Warp home** in each world: MARS Warp-to-Start, and Fuse-style `telestart` (L+Select to the start room).
4. **The relay card's open-check counts** (Standard and casual presets) tell you when the current hero has run dry.

**Go mode** comes when both finale gates are open:
- The station gate: N Infant Metroids, using MARS `required_metroid_count`.
- The castle gate: Graham's objectives and three Dracula souls.

Target: go mode at about 75-80% of seed time. The relay card announces it ("Both shadows stir"). Optional `soloGo`: either gate alone counts as go mode for the "Either Shadow" goal.

---

## 7. Win conditions and optional goals

| Goal | Description | Stage |
|---|---|---|
| **Both Shadows** (default) | Samus defeats SA-X and the Omega Metroid, and Soma defeats Graham, Julius and Chaos, in any order. Credits after the second | [S1] |
| Either Shadow | First finale wins. For Sprint | [S1] |
| Metroid Hunt | All N Infant Metroids, from both worlds, then the station finale only | [S1] |
| Soul Objectives | Graham objectives only, which may include station bosses; then the castle finale only | [S1] |
| **Rendezvous** | Both finales, and the final hit on each must be landed within 30 minutes of the other (in-game timer). This rewards setting up both heroes before committing | [S1] |
| **Mirror Shadows** | Samus faces Chaos (with the Graham check satisfied by three "Dracula relics", flag items, since she cannot equip souls; report 08 §4a). Soma faces SA-X and Omega | Samus half at [S2]; full at [S3] |

Optional side goals, shown on the relay card: all souls; 100% station; all 19 boss checks; "Clean relay" (finish with fewer than N relays, a race-meta challenge).

---

## 8. Seed length target and presets

**Targets:** Standard is 100-130 minutes at race pace and 2.5-4 hours casual. That is close to two AoSR races (40-75 minutes each) and on the short side of SMZ3's 1:04-3:07 range. Long enough that the two-hero routing matters; short enough to avoid SMZ3's "draining".

| Preset | Length (race / casual) | Key settings | Stage |
|---|---|---|---|
| **Duo Sprint** | 55-75 min / 1.5-2 h | Reduced worlds: castle up to the Clock Tower (no Forbidden Area, Cemetery or Chaotic Realm); station Main Deck plus Sectors 1, 2 and 4. 3 portals. Either Shadow. 4/6 Metroids | [S1] |
| **Duo Standard** | 100-130 min / 2.5-4 h | Section 2.4 settings. Fixed Six. Relay at save rooms. 3 Rift pairs. Both Shadows | [S1] |
| **Duo Marathon** | 2.5-3.5 h / 5-7 h | Shuffled-end portals. Castle AreaRandom. Station elevator shuffle. Bond on | [S1] |
| **Castle Duet** | 110-140 min / 3-4 h | Samus visits. Kindred on. Dominion checks linger. 8 portals | [S2] |
| **Crossed Wires** | 2-2.5 h / 4-5 h | Both visit. Mirror Shadows. Hunter ground, with room edits off | [S3] |
| **Team Relay** (2 players) | about 70% of Standard | One player per hero (below) | [S1] |

**Other options:**
- `startHero`: Soma / Samus / Random.
- `relay`: SaveRooms / PortalsOnly (classic SMZ3 feel) / Anywhere (later tech).
- `delivery`: Instant / **Courier**. In Courier, a parcel rides with its finder until that hero next crosses a portal. This is hard mode and makes portals matter even more.
- `riftPairs`: 0-5.
- `dominion`: Linger / AutoClaim.
- `hunterGround`: LogicForbids / RoomEdits.
- `crossShare`: 20-60%.
- `sphereBalance`: on/off.
- `relayCardCounts`: on/off.
- Plus the inherited Fuse and MARS options: enemy rando within each game (Fuse `RandomPMnn`; MARS's unwired `random_enemies.py` once wired), `levelexp`, `weight`, palettes and music.

**Two-player Team Relay** [S1] runs as two ROMs and two emulators, AP-style (report 05 §3):
- Player A only ever plays Samus; player B only ever plays Soma.
- Parcels stream between the instances. Portals become **exchange gates**: walking through one sends the walker's held Courier parcels and shows the partner's card.
- Rift switches work across players. The two players talk constantly ("I'm flipping the Clock Tower switch, go to the Habitation Deck").
- A racetime "team" category times the team when the second finale falls.

The single-cart variant is hot-seat: hand the GBA over at each relay.

---

## 9. What each stage needs, and what is still fun without stage 3

| Element | Needs | Stage |
|---|---|---|
| Game switch at a door (portal pull) | Warm reboot plus an SRAM handoff record. Fusion door hook (MARS `VariableConnections` site); Aria door sentinel or `LoadRoomEntities` hook (report 11 §4.3) | S1 |
| Relay at save points | The same switch, triggered from each game's save menu. Park record per hero | S1 |
| Shared SRAM block | Park positions, team items, the parcel queue, Rift flags, boss flags. About 6 KiB available (report 00) | S1 |
| Foreign pickups | Aria: a new item type 9 and icons in the `0x084F1060` sheet. Fusion: new `Upgrade_*` IDs plus a sprite in `major-tanks.gfx` (report 02 §6) | S1 |
| Relay card | A full-screen bitmap drawn during the fade from the shared block. Fusion side first, then Aria | S1 |
| Rift pairs | A room-load check of a shared flag in each game. Aria: swap a door entity for a wall entity. Fusion: hatch lock to `LOCKED`/`OPEN` (MARS `door_locks` / `LockHatches` event table). Switches reuse MARS consoles (Boiler Cooling, Animals, Auxiliary Power) or a candle-like Aria entity | S1 |
| 8 Aria boss checks | A pickup spawned on boss death (Fuse already converts non-pickup entities) | S1 |
| Graham objectives that accept station bosses | Shared boss flags read by the objective check (`0x080D4CEA`-`0x080D4D1C` region) | S1 |
| Cross-world hints | MARS `navigation_text`; Aria book and Hammer text in the string table | S1 |
| Two-agent generator with per-(hero, world) skill tables | Generator only | S1 (2 tables), S2 (+1), S3 (+1) |
| Samus walks into the castle; Dominion orbs; Samus HUD and damage scaling | Samus player object in Aria (Julius-slot takeover), soul-orb entity, Aria boss soul withheld from Samus | S2 |
| Mirror Shadows, Samus half (Dracula relics) | Graham check replaced with a flag check for Samus | S2 |
| Soma walks into the station; Hunter checks linger; Hunter ground; L-to-pull | Soma player in Fusion; attack-class to weakness-flag map; ladder-room flags | S3 |

**If stage 3 never ships**, the design still works, and Castle Duet is the flagship:
- The castle becomes shared ground. Samus is the fast, powerful scout who cannot claim souls, cannot shop and cannot face Graham. Soma is the slower claimer who levels up.
- The station stays Samus's home turf, where Soma's only presence is the parcels he sends and the Rift seals he opens.

This is the Portrait of Ruin shape: one place, two heroes with different keys, and you choose which one walks in. Every stage-3 feature on the list is an addition, not a dependency; nothing in Standard or Castle Duet assumes it.

---

## 10. Failure modes and counters

| Failure mode | How it would show | Counter |
|---|---|---|
| **Relay spam**: "always relay when stuck" makes the decision trivial | Players relay at every save room without thinking | Portal pulls give a better *position* than relays (the soft weight in 5.2, portals next to new targets), and Rift pairs reward planning. Relay is cheap so that it is never a chore; the decision is *where* the partner should be, not *whether* to switch |
| Tedium of one-second switches | 40+ switches in a seed | Fast doors (MARS QoL) and a target of 12-20 relays in Standard, checked by the generator's simulated route. The relay card has a skippable fade |
| **SMZ3 mental load / tracker dependence** | Players lose track of the parked hero | The relay card, partner icons on parcels, the open-check counts and the minimap dot for the parked hero |
| Samus trivialises the castle at [S2] | Space Jump in sphere 2, castle done in ten minutes | Her abilities stay shuffled. Dominion checks (8 boss souls), enemy souls, the shop and the Graham check are Soma-only, and castle combat is rescaled. Castle Duet also caps Samus-reachable castle checks per sphere through Kindred twins (Space Jump arrives with Giant Bat) |
| Both heroes stuck at once | Dead air | `sphereBalance`, with fills rejected otherwise |
| Parked hero in a bad spot | Partner resumes in a dead end or a heat room without Varia | Park positions exist only at save points and portal landings. Portal landings always sit next to a save point and are never behind a point of no return. Warp-home exists in both worlds |
| Points of no return | Fusion Navigation-after-Ridley, the escape timer; Graham without souls (bad ending); the Chaotic Realm | MARS removes the sector close and opens the escape. Relay is disabled during the escape and Chaos. The Graham door stays sealed until objectives and souls are met (Fuse `grahm` style), so the bad ending is unreachable |
| Death across the boundary | A death reloads an old save and loses parcels | Parcels, team items and flags are written to the shared block on pickup (the SMZ3 buffer pattern). A death reloads only the current hero's last save. After a pull, the respawn point is the landing save point (as SMZ3 resets Samus to the ship) |
| One hero's world feels like a detour | "Samus half is just a chore" | `crossShare` of 30-50%, both finales required, and hints in each world point at the other hero |
| Levelling imbalance | Soma under-levelled after long Samus stretches | Casual EXP (AoSR convention). Optional "rested EXP": EXP equal to 10% of the station enemies Samus killed is granted to Soma on relay. This is a flag in the shared block, cheap at [S1] |
| Race fairness | Relay timing or RNG differences | Deterministic switch. Timing from name entry to the last finale hit. Glitchless rules inherited from AoSR (shop glitch, 0 HP and zips banned) |

---

## 11. Why this is fun, in plain words

Every other combo randomizer asks *where is my next item?* This one also asks *who should go get it, and where should I leave the other one?*

You feel clever when Soma climbs to a portal for no reason of his own, just so Samus pops out next to the door her new keycard opens. You feel clever when you flip a switch in the Clock Tower and know, without looking, that a sealed hatch on the Habitation Deck just opened.

The two heroes stay themselves: Soma still levels, collects souls and fights Graham with the right three souls equipped, and Samus still absorbs Core-X and fights her own shadow. Each one is the other's best tool.

With a friend, it turns into a two-person radio show: "I've got your Speed Booster, go stand at the Greenhouse."
