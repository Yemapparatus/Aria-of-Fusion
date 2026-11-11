# 08 - Content inventory and movement/combat compatibility (Metroid Fusion x Aria of Sorrow)

Research date: 2026-11-10. All web sources were read during this session unless a claim is tagged LIKELY or UNVERIFIED.
Tags: **[V]** = VERIFIED (URL given in text or in Sources), **[L]** = LIKELY (consistent recollection or indirect evidence), **[U]** = UNVERIFIED (from memory, could not confirm).
"Block" = 16x16 px metatile unless stated. Fusion positions: 1 px = 4 sub-pixels; velocities in 1/32 px per frame.

---

## Bottom line

- **The two games' physics differ in scale by about 2x horizontally.** Samus's ground speed cap is 3.0 px/frame and her Speed Booster cap is 5.0 px/frame (derived from decomp constants, [V] constants / [L] arithmetic). Soma walks at 1.5 px/frame, Black Panther dashes at 4 px/frame and rush souls reach 6 px/frame [V, TASVideos]. Samus will cross Aria rooms about twice as fast as Soma walking, and Soma will feel slow in Fusion's long corridors unless Black Panther is given early.
- **The Fusion decomp is the main data source for Samus.** `metroidret/mf` (MIT, about 91% decompiled, US ROM only) gives exact physics constants, hitboxes, block types, hatch locks, sprite HP, damage and weakness tables [V]. **Nothing equivalent exists for Aria:** DSVEdit (constants), abyssonym's `aos_rando` tables and TASVideos RAM addresses are what there is. Soma's jump height, double-jump height, Hippogryph height, slide clearance and hitbox could not be sourced. They must be measured in mGBA. TASVideos gives the RAM addresses to do it with.
- **Fusion gates are almost all weapon-typed blocks, enemies or security levels, not door colours.** Fusion has **no missile, super-missile or power-bomb doors**. Its hatches are security locks only: gray and Levels 1-4 [V, `constants/connection.h`]. The other hard gates are: morph tunnels (about 1 block), bomb, power-bomb, missile, speed-boost and screw-attack blocks [V, `constants/block.h`], Geron barrier plants (one each needing missile, super missile, power bomb or stabilizer) [V, Randovania], Gadora eye doors, Zazabi-style pillars, heat, cold and lava, and water physics.
- **Aria's gates are mostly movement gates** (double jump, high jump, slide, bat, float, walk-on-water, walk-underwater, waterfall rush, time-stop rabbit) plus breakable walls. Samus covers almost all of them natively. Space Jump trivialises every vertical gate, and Morph Ball covers slide gaps if the gap is at least about 15 px tall. The remaining real Aria-side problems are the **story gates** (the three souls equipped against Graham for the true ending, Chronomage time-stop, ending triggers) and **water** (Skula / Undine semantics versus Gravity Suit).
- **Combat scale mismatch is about 10x.** Fusion enemy HP is single to low triple digits (Hornoad 4, Zebesian 90; bosses 50-4500, e.g. Nettori 2000, Ridley 4500) and Samus does 2-45 damage per hit. Aria enemies have 46-1200 HP (bosses 240-6000) and Soma does tens to hundreds per hit [V, sprite table / RPGClassics]. A cross-game damage conversion table, or HP rescaling on import, is mandatory. Fusion also has hard weakness bitflags (`WEAKNESS_*`). Many enemies are immune to plain beam, and some bosses (Zazabi, B.O.X., Nightmare) have **no** listed weakness flags and are scripted kills.
- **Fusion is heavily event-scripted.** Room states change with an event counter (RAM `0x03000B87`). Navigation rooms, SA-X chases and data rooms all drive the story. The MARS project already solves "non-linear Fusion" with about 30 ASM patches (`src/nonlinear/*.s`: `room-states.s`, `story-flags.s`, `security-unlock.s`, `bosses.s`, `data-rooms.s`, `open-escape.s` ...). GPLv3, armips [V]. **Reuse this rather than rediscovering it.**
- **Vanilla content counts.** Fusion: 20 major upgrades + 100 tanks (48 Missile, 20 Energy, 32 Power Bomb) across Main Deck plus 6 sectors, 11 bosses [V]. Aria: 12 named sectors (DSVEdit), 113 enemy IDs incl. 7 boss-only IDs, 59 weapons, 45 armor, 32 consumables, soul name tables of 55 red / 24 blue / 35 yellow / 6 ability [V, DSVEdit + aos_rando].
- **Run lengths.** Fusion WR any% 1:09:28 RTA (42:00 IGT), 100% 1:33:27 RTA [V, speedrun.com API]. Aria Soma glitchless 19:58, any% (no 0HP) 10:57, 100% all souls 56:36 [V]. Fusion randomizer seeds are anecdotally 1-2 h [L]. A combined seed will likely run 2-4 h for a casual player [L].
- **Biggest single design hazard:** both games have points of no return wired into story flags. Fusion: using a Navigation room after Ridley closes the sectors, plus the Operations Deck to Omega escape. Aria: defeating Graham without the three souls gives the bad ending; Chaotic Realm. Both games also have rooms whose geometry assumes the native moveset, such as Fusion vertical ladders and ledge grabs, and Aria waterfall rush and slide gaps.

---

## 1. Fusion inventory

### 1.1 Equipment (complete list)
Bitflags from `include/constants/samus.h` in `metroidret/mf` [V]:

| Group (RAM byte) | Bits |
|---|---|
| Suit/misc `SMF_*` (`0x0300131C`) | HIGH_JUMP, SPEED_BOOSTER, SPACE_JUMP, SCREW_ATTACK, VARIA_SUIT, GRAVITY_SUIT, MORPH_BALL, SA_X_SUIT (Omega suit colour) |
| Beams `BF_*` (`0x0300131A`) | CHARGE, WIDE, PLASMA, WAVE, ICE |
| Missiles/bombs `MBF_*` (`0x0300131B`) | MISSILES, SUPER_MISSILES, ICE_MISSILES, DIFFUSION_MISSILES, BOMBS, POWER_BOMBS |

RAM addresses are from the Data Crystal RAM map [V].
- **No Spring Ball item.** The "jumpball" comes bundled with Hi-Jump: Randovania defines `Can Use Springball = Hi-Jump and Morph Ball` [V]. No Grapple, no X-Ray [L].
- **Beams stack in vanilla.** Missiles are upgraded in place: Super, then Ice, then Diffusion. Each new missile type replaces the previous one [V thonky "Super Missiles replace your regular missiles"]. MARS has `beam-stacking.s` and `missile-stacking.s` to make this order-independent for randomizers [V].
- **Randovania pickup list** (Fusion) [V]: Charge, Wide, Plasma, Wave, Ice beams; Missile Launcher Data, Super, Ice, Diffusion Missile Data; Morph Ball, Morph Ball Bomb Data, Power Bomb Data; Hi-Jump, Space Jump, Speed Booster, Screw Attack; Varia, Gravity; Level 0-4 Keycards (security levels turned into items); Energy Tank, Missile Tank, Power Bomb Tank; and 20 "Infant Metroid" goal tokens.

### 1.2 Tank counts
- 48 Missile Tanks, 20 Energy Tanks, 32 Power Bomb Tanks = 100 [V thonky item list]. A Missile Tank adds +5 capacity [V thonky].
- Energy Tank +100, start at 99, max 2099 [L]. Power Bomb Tank amount [U]. The capacities from data downloads were not confirmed.

### 1.3 Sectors
Area IDs (RAM `0x0300002C`): 0 Main Deck, 1 SRX, 2 TRO, 3 PYR, 4 AQA, 5 ARC, 6 NOC; 7-9 are debug/test areas [V, Data Crystal + `constants/connection.h`]. Elevators connect the Main Deck to every sector, the Operations Deck, the Habitation Deck and the Restricted Zone (`enum Elevator`) [V].

| Area | Theme | Hazards / notes |
|---|---|---|
| Main Deck | Hub, docking bays, Operations Deck, Habitation Deck, Restricted Zone/Lab | Event-driven room states (power outage etc.) [L] |
| Sector 1 SRX | SR388 surface replica | Charge Core-X; Ridley late game [V] |
| Sector 2 TRO | Tropical | Zazabi, Nettori; Bomb data [V] |
| Sector 3 PYR | Pyrosphere (heat/lava) | Heat Damage and Lava Damage terms in logic; Varia for heat, Gravity for lava [V Randovania PYR]. Super Missile data, B.O.X. [V] |
| Sector 4 AQA | Aquatic | Water physics; Serris; Diffusion data [V] |
| Sector 5 ARC | Arctic | Cold Damage terms (Varia negates); Nightmare; Ice Missile and Power Bomb data [V] |
| Sector 6 NOC | Nocturnal | Barrier Core-X (Varia), B.O.X. 2 [V] |

Sector theme names (tropical, aquatic etc.) are [L] apart from the hazards verified above.

### 1.4 Bosses and rewards
Rewards, in vanilla order, are from the omegametroid boss guide and thonky [V]. HP comes from the `sPrimarySpriteStats` table in `src/data/sprite_data.c` [V; read through a summarizer, re-check before relying on single numbers].

| # | Boss | Where | Grants | Spawn HP (decomp) | Weakness flags (decomp) |
|---|---|---|---|---|---|
| 1 | Arachnus-X | Main Deck | Morph Ball (3 missiles crack the shell) | 150 | beam/bombs, missiles, PB, speed/screw |
| 2 | Charge Core-X | Sector 1 | Charge Beam | - | - |
| 3 | Zazabi-X | Sector 2 | Hi-Jump + Jumpball | 100 | NONE (scripted) |
| 4 | Serris-X | Sector 4 | Speed Booster | 50 | charge beam, missiles |
| 5 | B.O.X. | Sector 3 | (then Wide Core-X gives Wide Beam) | 1 (body handled separately) | NONE |
| 6 | Barrier Core-X | Sector 6 | Varia Suit | - | - |
| 7 | Yakuza-X | Main Deck | Space Jump | 1000 | charge, missiles |
| 8 | Nettori-X | Sector 2 | Plasma Beam | 2000 | charge, missiles, PB |
| 9 | Nightmare-X | Sector 5 | Gravity Suit | 1200 (Randovania note: 1800 total in 3 phases) | NONE |
| 10 | B.O.X. 2 | Sector 6 | Wave Beam | - | - |
| 11 | Ridley-X | Sector 1 | Screw Attack | 4500 | charge, missiles |
| 12 | SA-X | Operations Deck | Ice Beam (via the Core-X at the Omega fight) | 350 | can be frozen |
| 13 | Omega Metroid | Docking Bay | - (ends the game) | 1200 | beam/bombs |

Boss HP RAM addresses are on the TASVideos game resources page [V]: Arachnus `$030001C4`, Nettori `$03000234`, Ridley `$030007C4`, SA-X `$0300018C` and others.

**Data-room downloads** [V unless noted]:
- Missiles: Main Deck [L]
- Bombs: Sector 2
- Super Missiles: Sector 3
- Ice Missiles: Sector 5
- Diffusion Missiles: Sector 4
- Power Bombs: Sector 5 [V search summary / L]

### 1.5 Vanilla progression
Thonky chapter order [V]:
1. Beginning
2. Investigate Bio Signs (Missiles, Arachnus, Morph)
3. Investigate SRX (Charge)
4. Investigate TRO (Bombs, Zazabi, Hi-Jump)
5. Investigate AQA (Serris, Speed Booster)
6. Super Missiles (Sector 3, Level 2 security)
7. Varia Suit (Sector 6)
8. Ice Missiles (Sector 5)
9. Emergency in Sector 3 (B.O.X., Wide)
10. Survivors?
11. Power Bombs
12. Receive Important Information
13. Activate Auxiliary Power (Yakuza, Space Jump)
14. Restore the Reactor Core (Nettori, Plasma)
15. Trouble in Sector 5 (Nightmare, Gravity)
16. Find the Rogue Security Robot (B.O.X. 2, Wave)
17. Escape the Station (Ridley, Screw Attack)
18. Upgrade collection
19. Final Showdown

The pairing of rewards to chapters is [L], assembled from the chapter titles plus the boss table.

### 1.6 Endgame [V thonky]
1. Ridley-X falls in Sector 1 and gives Screw Attack. Sectors are open for item cleanup. **Using any Navigation Room then closes all sectors.**
2. Operations Deck: SA-X fight (about 15 charged hits, then a monster form, then a Core-X that escapes).
3. Activating the computer starts a **3-minute timer** (it pauses on the pause screen).
4. Main Deck to the Docking Bays: the Omega Metroid knocks Samus down to 1 energy. The SA-X Core-X returns, Samus absorbs it and gets the Ice Beam, and then the Omega Metroid fight follows. The ship arrives and the game ends.
5. Five endings depend on IGT (<2 h, 2-4 h, >4 h) and on 100% items [V thonky endings list].

### 1.7 Times
speedrun.com API, game "fusion" [V]:

| Category | RTA | IGT | Date |
|---|---|---|---|
| Any% | 1:09:28 | 42:00 | 2023-07-11 |
| 100% | 1:33:27 | 1:00:00 | 2023-07-18 |
| 0% | 1:16:28 | - | 2026-05-17 |
| 1% | 1:10:54 | - | 2026-05-12 |
| Any% memory corruption | 48:40 | - | - |

- Casual 100%: 4-8 h [L].
- Randomizer: one anecdotal report of MFOR finished in about 1 h 45 [V speedrun.com post via search summary]. Typical race seeds are 1-2 h [L].
- Fusion randomizers: MFOR (Kazuto, closed-ish; OpenMFOR is a decompilation of it), MARS (`MetroidAdvRandomizerSystem/mars-fusion-asm` + `mars-patcher-py`), and Randovania Fusion support (logic DB in `randovania/games/fusion/logic_database/`) [V].

---

## 2. Aria of Sorrow inventory
The lead knows this game, so this section stays compact and focuses on counts and machine-readable sources.

### 2.1 Areas
DSVEdit `constants/aos_constants.rb` `SECTOR_INDEX_TO_SECTOR_NAME` [V]: 0 Castle Corridor, 1 Chapel, 2 Study, 3 Dance Hall, 4 Inner Quarters, 5 Floating Garden, 6 Clock Tower, 7 Underground Reservoir, 8 The Arena, 9 Top Floor, 10 Forbidden Area, 11 Chaotic Realm, 12 Hardcoded rooms.
- Underground Cemetery is a sub-region with its own music and boss (Legion) [V VGMuseum], apparently inside sector 7 [L].
- `MAP_NUMBER_OF_TILES = 3008` [V].
- There is one "area", and the area is hard-coded in code (`AREA_LIST_RAM_START_OFFSET` comment) [V].

### 2.2 Bosses
These come from the VGMuseum stage list, the RPGClassics boss HP table and TASVideos [V]:

| Boss | Area | HP |
|---|---|---|
| Creaking Skull | Castle Corridor | 240 |
| Manticore | Chapel | 440 |
| Great Armor | Study | 650 |
| Big Golem | Dance Hall | 1200 |
| Headhunter | Inner Quarters | 700 per form |
| Death | Clock Tower | 2000 / 2444; another FAQ says 4444 |
| Legion | Underground Cemetery | 5000; weak to Holy |
| Balore | Arena | 4000 |
| Julius Belmont | listed under Floating Garden | 6000; resists Holy |
| Graham | Top Floor | 2000 / 2000 (+4000 halo) |
| Chaos | Chaotic Realm | 3x3000 then 3000 |

- Graham, Julius and Chaos drop no souls. Creaking Skull, Manticore, Great Armor and Big Golem reappear as normal enemies [V TASVideos].
- DSVEdit `BOSS_IDS = 0x6A..0x70` (7 boss-only IDs), and `BOSS_ID_TO_BOSS_INDEX` maps 11 boss IDs [V].

### 2.3 Progression souls
Ability souls (grey, 6) [V castlevaniadungeon + Almar's]:

| Soul | Effect | Source |
|---|---|---|
| Grave Keeper | Backdash | Found early, east of the start |
| Skeleton Blaze | Slide (Down+A) | After Big Golem, Dance Hall |
| Malphas | Double jump | After Great Armor, Study |
| Hippogryph | High jump | Hidden area behind a breakable wall near the top of the castle |
| Kicker Skeleton | Jump kick | Floating Garden |
| Galamoth | Lets Soma pass Chronomage's time-stop | After Legion, Cemetery |

Other progression-relevant souls [V castlevaniadungeon]:
- Flying Armor (blue, float by holding R)
- Giant Bat (blue, bat flight, 30 MP). Its soul is received in the room after Balore [V search summary of guides].
- Black Panther (blue, dash). VGMuseum FAQ: in the room after the "Throne Room boss" [V].
- Undine (yellow, walk on water)
- Skula (yellow, walk underwater)
- Rush souls Devil / Curly / Manticore. These are needed to push through the waterfall into the Forbidden Area [V VGMuseum FAQ + aos_rando `rush 612|613|614`].
- Chronomage (time stop; needs Galamoth first).

**abyssonym `aos_rando/tables/requirements.txt` logic** (soul IDs; US/JP) [V, verbatim]:
```
.def bat 602
.def hippogryph 805|bat
.def malphas 803|hippogryph
.def slide 802|bat
.def backdash 801
.def panther 603
.def float 601|panther|hippogryph
.def undine 701
.def skula 702
.def rush 612|613|614
.def kicker 803&804|hippogryph
.def reservoir skula&malphas
.def forbidden reservoir&undine&rush&malphas
.def long_jump malphas&float|hippogryph
.def inner_corridor float|malphas
.def dance_hall long_jump
.def inner_quarters dance_hall&slide|inner_corridor&long_jump
.def timestop 806&inner_quarters
.def floating_garden undine&malphas|hippogryph
.def top_floor inner_quarters&hippogryph|inner_corridor&hippogryph
.def clock_tower inner_corridor&hippogryph&skula|floating_garden|top_floor
.def dracula hippogryph&dracula_bullet&dracula_guardian&dracula_enchanted&21a&21b&21c
.def chaos dracula&skula
```
This is the most compact statement of Aria's gate graph: **bat substitutes for hippogryph and for slide; hippogryph substitutes for double jump**. The ID mapping is inferred from the `.def` names [L]: 801 Grave Keeper, 802 Skeleton Blaze, 803 Malphas, 804 Kicker, 805 Hippogryph, 806 Galamoth; 601 Flying Armor, 602 Giant Bat, 603 Black Panther; 701 Undine, 702 Skula.

**Endings** [V Wikipedia]:
- False ending: beat Graham **without** Flame Demon (red), Giant Bat (blue) and Succubus (yellow) equipped.
- True ending: beat Graham with all three equipped, then Julius, then the Chaotic Realm and Chaos.
- Bad ending: lose to Chaos.

Flame Demon is in the Forbidden Area [V guide summary]. The required-soul IDs live at US ROM `0x0D4CF0` / `0x0D4CF6` / `0x0D4CFC` (aos_rando `$dracula_bullet/guardian/enchanted`) [V]. The Ancient Books give hints [V].

### 2.4 Counts [V DSVEdit / aos_rando `tables_list.txt`]

| Content | Count | US ROM table / record size |
|---|---|---|
| Enemies (`ENEMY_IDS 0x00..0x70`) | 113 | `0xE9644`, 36 B each |
| Common enemies | 106 | |
| Boss-only IDs | 7 | |
| Weapons | 59 | `0x505D3C`, 28 B |
| Armor | 45 | `0x5063B0`, 20 B |
| Consumables | 32 | `0x505B3C`, 16 B |
| Red (bullet) souls | 55 named (table 56) | |
| Blue (guardian) souls | 24 named (table 25) | |
| Yellow (enchant) souls | 35 named (table 36) | |
| Ability souls | 6 | |
| Julius skills | 4 | |
| Shop entries | 130 | |

- The monster record holds HP, MP, XP, ATK (1 B), DEF (1 B), soul type, soul ID and weakness bitfield (2 B) [V aos_rando `monster_table.txt`].
- Entity types include "Hard mode pickup" and "All-souls-found pickup" [V], so item placement must respect mode-specific pickups.
- Room count: not found. Item-location count: aos_rando logic numbers locations `item_03`..`item_75` (about 115 slots) [V, approximate].

### 2.5 Modes [V Wikipedia; VGMuseum FAQ]
- New Game+, Hard Mode, Boss Rush and Julius Mode unlock after a clear.
- Boss Rush prizes (Positron Rifle, Valmanway, Excalibur) depend on the clear time [V VGMuseum FAQ].
- Weapon categories are mostly medieval (swords, axes, spears) plus a handgun [V Wikipedia]. Fuller category list [L]: knives/short swords, swords, great swords, rapiers, spears, axes, hammers/clubs, fists (Cestus/Kaiser Knuckle), guns (Handgun, RPG, Positron Rifle).

### 2.6 Times [V speedrun.com API "aos"]

| Category | Time |
|---|---|
| Soma any% | 2:32 (death-warp/0HP glitch) |
| Any% no 0HP | 10:57 |
| Glitchless | 19:58 |
| All Bosses | 13:56 |
| 100% All Souls | 56:36 |
| Julius any% | 2:15 |
| Julius glitchless | 6:17 |

- Casual first clear: 6-10 h [L].
- The AROS randomizer (tukkek) targets "runs of two hours or more" [V].

---

## 3. Movement metrics side by side

### 3.1 Units and screen
- **Both games:** the GBA screen is 240x160 px, i.e. 15x10 blocks.
- **Fusion:**
  - 1 block = 16 px = 64 sub-pixels (`PIXEL_PER_BLOCK 16`, `SUB_PIXEL_RATIO 4`) [V `include/types.h`].
  - Velocity unit = 1/32 px per frame (`SUB_PIXEL_TO_VELOCITY(x) = x*8`) [V `macros.h`; Data Crystal says "X velocity in 1/32 pixels"].
  - Hatches are 4 blocks tall (`HATCH_VERTICAL_SIZE 4`) [V].
- **Aria:**
  - DSVEdit models GBA rooms as screens of 8x8 tiles of 32x32 px, i.e. 256x256 px per screen [V `gba_constants.rb`]. Whether collision is 16 px or 32 px granular is [U]. Measure in mGBA.
  - Soma position is a 32-bit value: top 2 bytes are px, the 3rd byte is sub-pixels (1/256 px) [V TASVideos].

### 3.2 Samus (Fusion)
Constants from `include/constants/samus.h` [V]. Pixel and frame conversions are mine [L]; verify with RAM `0x0300125A/5C/5E/60`.

| Metric | Constant | Value |
|---|---|---|
| Ground run cap | `SAMUS_X_VELOCITY_CAP` = 1/8 block + 1 px | **3.0 px/f** |
| Ground accel | 0.75 sub-px | 0.1875 px/f^2 |
| Air horizontal cap | `MID_AIR_X_VELOCITY_CAP` = 1.5 px | **1.5 px/f** (matches TASVideos) |
| Morph air cap | 1 px + 1 sub-px | 1.25 px/f |
| Speed Booster cap | `SAMUS_X_SPEEDBOOST_VELOCITY_CAP` = 1/4 block + 1 px | **5.0 px/f** |
| Shinespark horizontal | 1/4 + 1/8 block | 6.0 px/f |
| Shinespark diagonal | x 5.0, y 3.0 | px/f |
| Jump initial vy, no Hi-Jump | `SAMUS_LOW_JUMP_VELOCITY` | 5.3125 px/f, giving about **75 px apex (4.7 blocks)** |
| Jump initial vy, Hi-Jump | `SAMUS_HIGH_JUMP_VELOCITY` | 6.875 px/f, giving about **126 px apex (7.9 blocks)** |
| Gravity | `SAMUS_Y_ACCELERATION` = 0.75 sub-px | 0.1875 px/f^2 |
| Terminal velocity | `SAMUS_TERMINAL_VELOCITY` | 6.875 px/f |
| Wall-jump x | 1/8 block | 2.0 px/f |
| Ledge-grab x range | `SAMUS_LEDGE_GRAB_X_RANGE` | 1/2 block (8 px) |
| Horizontal ladder speed | 1 px | 1.0 px/f |
| Space Jump re-jump lockout | | 13 frames after falling starts [V TASVideos] |
| Charge Beam full charge | | 64 frames; Diffusion 127 frames [V TASVideos] |

The jump apex figures assume gravity applies every frame with A held and no hold-time logic. That is [L]: the jump-hold code was not read. Measure.

**Hitbox** (`sSamusCollisionOffsets[7]` in `src/data/samus_data.c`, sub-pixels, origin at the feet) [V values]. Mapping the indices to `enum SamusCollisionType` (STANDING, MID_AIR, CROUCHED, 3, SPINNING, MORPH_BALL, MORPH_BALL_MID_AIR) is [L]:

| State | Height | Width |
|---|---|---|
| Standing | 124 sub-px = **31 px** (about 2 blocks) | ±30 sub-px = **15 px** |
| Mid-air | 28 px | 15 px |
| Crouched | 23 px | 15 px |
| Spinning | 23.5 px | 16 px |
| Morph ball | **15 px**, 14 px airborne | 16 px |

So Samus fits a 1-block tunnel only when morphed, and a 2-block gap standing.

Samus poses include ledge hang/pull-up, vertical and horizontal ladders, wall jump, shinespark, Space Jump and Screw Attack (`enum SamusPose`) [V].

### 3.3 Soma (Aria) [V TASVideos unless noted]

| Metric | Value |
|---|---|
| Walk | 1.5 px/f |
| Backdash | Faster than walking at start; one per 26 frames. Backdash-cancel spam: 24.375 px per 10 frames (about 2.4 px/f); "backstab dance" about 2.2 px/f |
| Black Panther | 4 px/f |
| Kicker Skeleton | 4 px/f horizontal |
| Rush souls (Devil/Curly/Manticore) | up to 6 px/f, the fastest |
| Wall ejection | 8 px/f upward |
| Hippogryph | L in mid-air (or Up+L from the ground) |
| Jump / double jump / Hippogryph height | **not found**; measure via `0x02000528` (Y) / `0x02000530` (Y speed) |
| Slide clearance | not found |
| Bat flight speed | not found |
| Hitbox | not found. Zip mechanics note side walls lack vertical collision checks; minimum wall clip about 1.5 px for Soma, 2 px for Julius [V castlevaniaspeedruns diff] |

Other Aria RAM [V TASVideos]:
- Camera X/Y: `0x0200A09A/9E`
- HP / MP / max: `0x0201327A/7C/7E/80`
- RNG: `0x02000008`
- Frame counter: `0x020000AC`

---

## 4. Traversal compatibility

### 4a. Samus in Aria's castle
Mapped against aos_rando gate tokens.

| Aria gate | Samus answer | Notes |
|---|---|---|
| `malphas` (double-jump height ledges) | Hi-Jump; wall jump; Space Jump | Hi-Jump apex of about 7.9 blocks likely exceeds a Malphas double jump [U, measure] |
| `hippogryph` (tall shafts, Top Floor) | Space Jump (infinite), shinespark, wall jumps | Space Jump trivialises every vertical gate in Aria |
| `float` (Flying Armor wide gaps) | Space Jump; Speed Booster run-off; spin-jump distance | |
| `slide` (low gaps) | Morph Ball (15 px tall) | Works if the gap is at least 16 px. If Aria slide gaps are 32 px (DSVEdit tile), crouch (23 px) or morph both fit [U] |
| `bat` | Space Jump + Morph | |
| `skula` (walk underwater) | Gravity Suit (full underwater movement); without it, water physics apply | Aria water needs "is_water" mapped to Fusion's water room effect, or treat it as a gate requiring Gravity [L] |
| `undine` (walk on water surface) | Gravity + jump, or Space Jump over | |
| `rush` (waterfall into Forbidden Area) | Speed Booster / Screw Attack as the "push through" | Needs custom collision logic for the waterfall object [U] |
| Breakable walls | Beam/missile/bomb by block type | Aria breakables are hit-to-break; map them to Fusion `BLOCK_TYPE_SHOT_*` or a dedicated "candle-like" sprite |
| Chronomage time-stop (`timestop 806`) | No Fusion analogue | Story gate: grant via an item, or remove |
| Boss doors / Aria transitions | Aria doors are open transitions; no colour locks | Samus needs nothing |
| True-ending soul check | Samus has no soul slots | Must become a flag/item check (e.g. three "Dracula power" pickups) |

**Trivialised by Samus:** all of Clock Tower and Top Floor verticality (Space Jump), Dance Hall slide gaps (morph), most of Reservoir (Gravity). **Blocking Samus:** only story/scripted things (Chronomage, Graham ending check, Hammer/Mina cutscene triggers) and anything needing a soul-specific object interaction (the waterfall).

### 4b. Soma in Fusion's station

| Fusion gate (source) | What it needs for Samus | Candidate Soma equivalent |
|---|---|---|
| Morph tunnel (1 block high) | Morph Ball | **Slide** (Skeleton Blaze), if slide clearance is 16 px or less [U]; otherwise **Giant Bat** form. aos_rando already treats bat as a slide substitute |
| Bomb block (`BLOCK_TYPE_BOMB_REFORM`, bomb chains) | Bombs / PBs; Screw Attack for single blocks | Weapon hit with a "down-thrust" class: a bullet soul that travels low; Kicker Skeleton dive kick |
| Missile block / Gadora eye door | Missiles, ≥5 Missiles or Charge (Gadora) | Any bullet soul (MP cost as the "ammo") |
| Super-Missile Geron | Super Missiles (or Screw/PB with a setting) | High-damage bullet soul class (e.g. ≥X damage threshold), or a specific red soul as the key |
| Power Bomb block / PB Geron | Power Bombs | A guardian/bullet soul with screen-wide AoE; a "Power Bomb" soul item |
| Speed-boost block (`BLOCK_TYPE_SPEED_BOOST_*`; also "speedboost on ground" damage) | Speed Booster | **Black Panther** (4 px/f dash) or a rush soul (6 px/f) |
| Screw-attack block | Screw Attack | Rush souls (Devil/Curly/Manticore), or Kicker Skeleton |
| Shinespark-only heights | Shinespark | Hippogryph |
| Wall-jump / Hi-Jump ledges | Hi-Jump, wall jump | Malphas double jump; Hippogryph |
| Space Jump shafts | Space Jump | Giant Bat flight (MP-limited); Hippogryph + Malphas |
| Vertical ladders / horizontal ladders (monkey bars) | Native | **Hard block.** Soma has no climb. Fill with platforms, or give Soma a ladder pose |
| Ledge grab | Native | Usually compensated by double jump; check each room |
| Security hatches L1-L4 (gray/blue/green/yellow/red) | Security rooms or Keycards | Keycards as items: character-agnostic, reuse Randovania's model |
| Heat rooms (PYR) | Varia | Fire-resistance armor or enchant soul; or "Varia" as a shared item |
| Cold (ARC) | Varia | Same, with cold resistance |
| Lava | Gravity (+ Varia) | Undine (walk on surface)? A cross-game "Gravity" item |
| Water (AQA, flooded rooms) | Gravity for full movement | **Skula** (walk underwater) maps cleanly. Undine for surfaces |
| Pillars (Zazabi-style) | Bombs / Wave / Diffusion | A bullet soul that passes through walls, or a bomb-like attack |
| Pit/crumble blocks | Nothing | Nothing |
| Frozen-enemy platforms | Ice Beam / Ice Missiles | An ice bullet soul that freezes enemies |

### 4c. Combat compatibility

| | Fusion | Aria |
|---|---|---|
| Enemy record | spawn HP, contact damage, suit-reduction type, weakness bitfield (`WEAKNESS_BEAM_BOMBS, CHARGE_BEAM, MISSILES, SUPER_MISSILES, POWER_BOMB, SPEEDBOOSTER_SCREW_ATTACK, CAN_BE_FROZEN`), drop weights (health / missile / red X) [V] | HP, MP, XP, ATK, DEF, soul type/ID, weakness bitfield, common/rare drops (36 B record) [V] |
| Example enemy HP | Hornoad 4, Zebesian 90, Gold Zebesian 135 [V] | Zombie Soldier 46, Student Witch 80, Alastor 1200 [V] |
| Example boss HP | Serris 50, Arachnus 150, SA-X 350, Yakuza 1000, Nightmare 1200, Omega 1200, Nettori 2000, Ridley 4500 [V] | 240-6000 (see 2.2) |
| Player damage per hit | Power beam 2, charged 6; Charge 4/20; Wide 9/45; Missile 10, Super 30, Ice 40, Diffusion 45; Bomb 8; PB 50 (TASVideos table, partly ambiguous) [V/L] | Weapon ATK + STR minus enemy DEF, element multipliers; tens to hundreds [L] |
| Player health | 99 + 100 per E-tank [L] | Level-based HP; formula [U] |
| Enemy contact damage | 15-99 (Hornoad 15, Zebesian 94, SA-X 99) [V] | per-attack ATK values (RPGClassics lists them) |

**Implications:**
- Fusion enemies would melt to Soma, and Aria enemies would be bullet sponges to Samus (e.g. a 46 HP zombie takes 23 power-beam shots). Use a per-character damage scale, or rescale imported enemy HP on spawn.
- Fusion "immune unless flag" semantics must be preserved, because they *are* the gates (Gerons, Gold Zebesians immune to plain beam). Soma needs a mapping from attack class to Fusion weakness bit, for example:
  - melee weapon → BEAM_BOMBS (+ CHARGE_BEAM for heavy weapons)
  - bullet soul → MISSILES
  - high-MP bullet → SUPER_MISSILES
  - AoE guardian → POWER_BOMB
  - rush / Black Panther → SPEEDBOOSTER_SCREW_ATTACK
  - ice-element soul → CAN_BE_FROZEN
- Aria weaknesses are elemental (Holy, Sword, Fire, Stone, Darkness, Poison...). Samus's weapons need element assignments (e.g. Plasma = Fire, Ice = Ice, Wave = Electric/Holy [design]).
- **Special-mechanic bosses:**
  - Fusion: Zazabi (no weakness flags; scripted), B.O.X. (HP 1 body + parts), Nightmare (3-phase, no flags), Serris (speed-dependent), Omega Metroid (scripted 1-HP hit, then Ice Beam via SA-X core), SA-X (freezable).
  - Aria: Legion (break 4 shell parts, otherwise no soul), Balore, Graham (soul-equip check for the ending), Death (scythe phase), Chaos (3 parts), Headhunter.

---

## 5. Other things a combined-world designer must know

**Fusion**
- Event counter and room states (`0x03000B87` event, `0x03000060` sub-event; `DOOR_TYPE_LOAD_EVENT_BASED_ROOM` flag) [V]. Rooms change geometry and enemies by story phase.
- Navigation rooms close the sectors after Ridley [V].
- The SA-X encounters are scripted chases. MARS ships `qol/sax-softlock.s`, a known softlock [V].
- Restricted Lab destruction and the escape timer are one-way.
- Data rooms are cutscenes.
- Security levels are global unlocks.
- Points of no return: Operations Deck computer (timer), Restricted Zone [L].

**Aria**
- Graham ending check: no-souls means a game-ending bad route [V].
- Chronomage needs Galamoth [V].
- Legion's soul is missable unless all 4 shell parts are broken [V VGMuseum FAQ].
- The Chaos Ring needs all souls [V].
- Hard-mode-only pickups exist (entity type 5) [V].
- Boss Rush prizes are time-gated [V].
- Death-warp, 0HP and out-of-bounds glitches exist (TASVideos) and can break logic, but are irrelevant to casual play [V].
- Soul drops are RNG-based. aos_rando moves required souls into soul statues, so no farming is needed [V].

**Cross-game**
- Fusion's map/minimap (`02037C00-7FFF` explored map) and Aria's map (3008 tiles) are separate systems.
- Area transitions between the games need a shared "world ID".

---

## What this means for the project

**Reuse**
- `metroidret/mf` (MIT) for every Samus constant, sprite stat, block and hatch type, and pose.
- MARS `mars-fusion-asm` (GPLv3) for de-linearising Fusion: room states, story flags, security unlock, bosses, data rooms, open escape, start location, tank-majors.
- Randovania's Fusion logic DB (GPL-3.0, JSON per sector) as the Fusion half of the logic graph and as a vocabulary of gate types.
- abyssonym `aos_rando` tables (no license shown, so treat as reference only) and the lead's own Aria randomizer for the Aria half.
- DSVEdit constants for Aria table addresses.

**Hard problems**
1. Porting Samus into Aria's engine, or Soma into Fusion's, means re-implementing physics with a known constant set. The Samus side is fully documented; the Soma side needs measurement or disassembly.
2. Fusion ladders and ledge grabs.
3. Fusion's weakness-flag gating versus Aria's elemental damage.
4. Both games' story scripting.
5. Unknown Aria collision granularity (16 vs 32 px).

**Recommended next steps**
1. Write an mGBA Lua measurement script that logs Soma's Y position and speed (`0x02000528/30`) and Samus's (`0x0300125C/60`) per frame for: jump, double jump, Hippogryph, slide, bat, and Samus normal and Hi-Jump. This fills the table in 3.3 and validates the derived values in 3.2.
2. Read the AoS collision format (DSVEdit `aos_constants.rb` / room layer code) to settle block size and slide-gap height.
3. Build the Fusion-gate to Soma-ability table (4b) into a shared logic vocabulary, e.g. Randovania-style resources: `Morph`, `BreakBomb`, `BreakPB`, `Boost`, `Screw`, `HighJump`, `Flight`, `Underwater`, `HeatProt`, `ColdProt`, `Keycard L1-4`.
4. Decide on the damage-scaling approach.

---

## Open questions
- Soma's jump, double-jump, Hippogryph, slide-clearance and hitbox values (measure in mGBA).
- Aria collision tile size and room size convention (DSVEdit models 32 px tiles; verify in-game).
- Fusion jump hold logic (whether the derived apexes are right) and the Speed Booster charge distance and frames (`0x03001253` counter).
- Exact pairing of Fusion's 1-20 Infant Metroid tokens in Randovania with goals.
- Fusion missile and PB capacity per data download and per PB tank.
- Total Aria rooms and item locations; the in-game soul total (name tables give 55/24/35/6).
- Soma's base stats and the Aria damage formula.

---

## Sources
- https://tasvideos.org/GameResources/GBA/MetroidFusion: Fusion RAM, boss HP addresses, damage table, movement tricks.
- https://tasvideos.org/GameResources/GBA/CastlevaniaAriaOfSorrow: Soma speeds, RAM addresses, glitches.
- https://github.com/metroidret/mf: Fusion decomp, MIT, US ROM; about 91% decompiled.
- https://raw.githubusercontent.com/metroidret/mf/master/include/constants/samus.h: physics constants, equipment flags, pose enums.
- https://raw.githubusercontent.com/metroidret/mf/master/include/types.h: block, pixel and sub-pixel sizes.
- https://raw.githubusercontent.com/metroidret/mf/master/include/macros.h: velocity unit macro.
- https://raw.githubusercontent.com/metroidret/mf/master/src/data/samus_data.c: Samus collision offsets.
- https://raw.githubusercontent.com/metroidret/mf/master/include/constants/block.h: destructible block types.
- https://raw.githubusercontent.com/metroidret/mf/master/include/constants/connection.h: areas, hatch locks, elevators.
- https://raw.githubusercontent.com/metroidret/mf/master/src/data/sprite_data.c: sprite HP, damage and weaknesses.
- https://raw.githubusercontent.com/metroidret/mf/master/include/structs/samus.h: Equipment and Physics structs.
- https://datacrystal.tcrf.net/wiki/Metroid_Fusion/RAM_map: Fusion RAM map.
- https://github.com/randovania/randovania/tree/main/randovania/games/fusion: Randovania Fusion logic and pickup DB.
- https://raw.githubusercontent.com/randovania/randovania/main/randovania/games/fusion/logic_database/header.txt: items, templates, dock types.
- Randovania `Sector 3 PYR.txt` and `Sector 5 ARC.txt`: heat, lava and cold requirements.
- https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm and its `src/main.s`: MARS patch list, GPLv3, armips.
- https://www.thonky.com/metroid-fusion/ and its item-list, endings-list, super-missiles, missiles, investigate-srx, escape-the-station and final-showdown pages.
- https://omegametroid.com/?p=1702: Fusion bosses and rewards.
- https://www.speedrun.com/api/v1/games/fusion/records and https://www.speedrun.com/api/v1/games/aos/records: current WRs.
- https://en.wikipedia.org/wiki/Metroid_Fusion and https://en.wikipedia.org/wiki/Castlevania:_Aria_of_Sorrow: overviews, endings, modes.
- https://github.com/abyssonym/aos_rando and its `tables/requirements.txt`, `tables/tables_list.txt`, `tables/monster_table.txt`, `tables/weapon_table.txt`: Aria logic and table addresses.
- https://github.com/tukkek/aros: AROS randomizer (US ROM).
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/constants/aos_constants.rb and `gba_constants.rb`: Aria sectors, ID ranges, record sizes, GBA screen model.
- https://castlevaniadungeon.net/Arsenal/ariasouls3.html and ariasouls4.html: blue, yellow and ability souls.
- https://castlevaniadungeon.net/games/ariastages.html: Aria areas.
- http://almarsguides.com/retro/walkthroughs/GBA/games/CastlevaniaAriaofSorrow/Misc/Lists/Abilities/: ability soul sources.
- https://vgmuseum.com/mrp/NewCV/stage-aos.htm: area bosses.
- https://www.vgmuseum.com/mrp/cv-aos/documents/aos-walkthrough.txt: FAQ (Legion soul, Boss Rush prizes).
- https://shrines.rpgclassics.com/gba/cvaos/bosses.shtml and enemies.shtml: Aria HP tables.
- https://castlevaniaspeedruns.com/Special:MobileDiff/2911: AoS zips and wall-clip data.
- Unreachable: metroid.fandom.com and castlevania.fandom.com (HTTP 402), metroidwiki.org, strategywiki.org and kb.speeddemosarchive.com (HTTP 403).
