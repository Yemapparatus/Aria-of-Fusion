# Documentation index

The studies, reviews and research below were written in the bootstrap phase (2026-11-10); the `m1-*`, `m2-*`,
`m3-*`, `m4-*` and `port-*` documents record what was built and measured on 2026-11-11. Order of authority:
`design/00-lead-directives.md` first, then `design/architecture.md`, then the reviews, then the studies, then research.
Where a review contradicts the study it reviews, the review's evidence wins.

## Suggested reading order

1. `design/00-lead-directives.md`: what the lead asked for, in the lead's words. Read it in full.
2. `design/architecture.md` sections 1-2 (the architecture on one page; where each directive is satisfied), then
   section 10 (roadmap), 11 (risks) and 12 (open questions for the lead).
3. `../tools/README.md`: what the build and tests do today.
4. `design/gameplay-loops.md`: how the combined game is meant to play.
5. The study and review pair for whatever you are working on (table below). Read the review alongside the study.
6. Research reports as needed, starting with `research/00-gaps-and-contradictions.md`, which corrects reports 01-08.

## Design (`design/`)

| Document | One line |
|---|---|
| `00-lead-directives.md` | The lead's decisions with dates and quotes: one integrated world, either hero anywhere, swap at any time, one body, GPL-3.0, fusecv's list approved, first-playable concession, 32 MiB target. Outranks everything. |
| `architecture.md` | Version 3, the design of record: memory maps, crossing, SRAM sharing, swap, front end, character ports, randomizer pipeline, interleaved world, licence, decision records AD-01 to AD-45, roadmap M0-M7, risks, open questions. |
| `feasibility-combined-rom.md` | One 32 MiB image holding both games, Aria relocation by a pointer list, and how the engines hand over. Holds tables derived from fusecv's list (allowed since 2026-11-11). |
| `review-combined-rom.md` | Adversarial review of the combined-rom study: holds with changes (SRAM erasure by Fusion's boot, relocation gate, hygiene). |
| `feasibility-samus-in-aria.md` | Samus with her real Fusion moveset as Aria's player; main risks are collision geometry and Aria's slot-0 player contract. |
| `review-samus-in-aria.md` | Review of the Samus-in-Aria study: holds with changes. |
| `feasibility-soma-in-fusion.md` | Soma as new code against Fusion's engine behind a "Samus proxy", physics measured from both games. |
| `review-soma-in-fusion.md` | Review of the Soma-in-Fusion study: holds with changes. |
| `feasibility-character-swap.md` | Changing the active hero in place at any moment; measured with an in-place Soma/Julius swap spike in Aria. |
| `review-character-swap.md` | Review of the character-swap study: holds with changes. |
| `feasibility-randomizer-core.md` | Generator, logic, item model, world connection, patch pipeline and licences. |
| `review-randomizer-core.md` | Review of the randomizer-core study: holds with changes. |
| `feasibility-world-interleave.md` | Making the two maps one world through boundary rooms; the lead's Sector 1 tube to Dance Hall example as a data-only pairing. |
| `review-world-interleave.md` | Review of the world-interleave study: holds with changes (its supply figures replace the study's). |
| `m1-crossing-prototype.md` | The first real crossing as built: the kernel hand-over, the token, the patch framework, the Sector 1 tube to Dance Hall link, measured black time, and the emulator-only assumptions. Starts with how to play the demo. |
| `m1-fusion-track.md` | Fusion's side of a crossing: arriving in a room with no title or menu, leaving through a listed area-connection door. |
| `m1-aria-track.md` | Aria's side of a crossing: arriving through a room's door record, leaving through a listed door. |
| `m1-shared-save.md` | The shared save as built: the chip layout by rows, the seven kernel patches, the directory of live copies, the save API, how each game saves on leaving and resumes on arriving, the write-ownership proofs, and what native saves, deaths and soft resets do today. |
| `m1-front-end.md` | The kernel's new/continue screen and one save point for both worlds, as built: the checkpoint model, the directory format, how an engine is entered (arrival, continue, new), what each game's save, death and reset hooks do, the power-cut proofs, and the demo's walk to a statue. |
| `m1-mars-base.md` | The combined image on MARS's base patch (open-world Fusion) as a variant: how the base is chosen and guarded, what changed at each Fusion site and symbol, the checks on the MARS image, how to play the MARS demo, why the station is not open without per-seed data, and (section 19) the seeded demo base built with MARS's own patcher, what the tube room's surroundings really need (Screw Attack, Morph Ball, Space Jump) and why that route looks one-way. |
| `m1-sram-findings.md` | Every save-chip access in both games, traced; why nothing survives a crossing today; a proposed two-file shared layout with ten choke-point patches. The research behind `m1-shared-save.md`, which built seven of them. Corrects architecture section 3.2 in three places. |
| `gameplay-loops.md` | The design panel's conclusion on how the game plays, by stage S1-S3. Written before the lead chose one body: its two-body and parked-partner material is not wanted. |
| `loops/adventure.md` | Proposal "Twin Eclipse": adventure-first, long save-and-return exploration. |
| `loops/duo.md` | Proposal "Duo Relay": two-heroes mechanics (two-body parts are superseded by the one-body directive). |
| `loops/race.md` | Proposal "Crossfade": race-first seeds of 60-100 minutes. |
| `loops/staged.md` | Proposal "Two Hearts": fun at every delivery stage; the basis of the first playable seed. |
| `loops/wildcard.md` | Proposal "DOMINION": a shared boss board across both worlds with a draft. |

## Boundaries (`design/m2-*.md`, written in the one-hour push of 2026-11-11)

The lead's direction: crossing into the other world must be possible wherever a sector or a castle area changes.
Start with `m2-boundaries.md`.

| Document | One line |
|---|---|
| `m2-boundaries.md` | One page: what works at all 66 boundary ends, the six-crossing tour of a bridged world, and what is not done. |
| `m2-boundaries-aria.md` | Aria's 16 transition rooms as 32 crossing ends, generated from the ROM by `tools/aria_bounds.py`. |
| `m2-boundaries-fusion.md` | Fusion's 7 sector tubes and 3 one-block passages as 20 crossing ends; what a fresh Samus can do from each. |
| `m2-boundaries-elevators.md` | Fusion's 7 elevators as crossing ends: leaving by a ride, arriving by riding in. |
| `m2-world-links.md` | The link table a seed uses to join any end to any other, its rules, and the bridged-world generator `tools/world_links.py`. |
| `m2-boundary-facts.md` | One table (`crossings/boundary-facts.json`) of what every end asks of each hero, with the evidence for each entry. |
| `m2-mars-seed-bounds.md` | Describing Fusion's boundaries once in a seed so MARS's elevator and shortcut shuffle never disagrees with our links. |
| `m2-world-page.md` | The shared world page's data and a host renderer (`tools/world_page.py`). |

## Either hero in either world (`design/m3-*.md`, 2026-11-11)

| Document | One line |
|---|---|
| `m3-heroes.md` | One page, as built after stage 4: New asks which hero and that hero plays both worlds; the lead's reported faults one by one; the demo's links and routes; the map of what the two hero units use (patch sites, RAM, OBJ tiles, palette rows); the stage 4 integration (conflicts, repairs, what was run); the list of what does not work. Start here. |
| `m3-hero-kernel.md` | The kernel's hero block on the save chip (active hero, one record per hero, live and committed), the hero API, the hero question on the screen, and the two hero units in the build. |
| `m3-samus-in-aria.md` | The Samus unit (`src/samus`): Fusion's own Samus code as the player in Aria, behind the kernel's active-hero byte. |
| `m3-soma-in-fusion.md` | The Soma unit (`src/soma`): a new-code Soma as the player in Fusion, on all three Fusion bases. |

## Stage 4: a demo world both heroes can roam, and the heroes' worst faults (`design/m4-*.md`, 2026-11-11)

Six pieces, each built on its own branch and merged on `stage4/integration`; `m3-heroes.md` section 7 says what the
merge changed, and each document has a note at its top.

| Document | One line |
|---|---|
| `m4-demo-world.md` | The demo's links at the worlds' own boundaries (Sector 1's elevator and the castle's `00-04`), a start per hero, what was walked, the traps, and why not a larger world. |
| `m4-survey-castle.md`, `m4-survey-station.md` | The surveys behind it: starts, boundary ends, saves and traps on each side, with the walked runs. |
| `m4-samus-weapons.md` | Samus's missiles, bombs, power bombs, Screw Attack and charged shot in the castle: causes, repair, the survey of Aria's sprite space, limits. |
| `m4-samus-life.md` | Samus's life in the castle: her own death, her figures on the HUD and the pause screen, the hit scale inside Aria's DamagePlayer, what she collects, statues. |
| `m4-soma-combat.md` | Soma's swing, red soul (the Winged Skeleton's spear) and MP on the station, measured against Aria's own Soma frame by frame. |
| `m4-soma-life.md` | Soma's life on the station: the hit's own damage, Aria's flinch and death frames, the room's damage, refills, Samus's kit while he plays. |
| `m4-sound.md` | Each visiting hero's own sounds through the host game's sound driver, read from the drivers' RAM (nothing was heard). |

## A short repair pass (`design/m5-*.md`, 2026-11-12)

Cut short to save usage; each builder finished one item.

| Document | What it holds |
|---|---|
| `m5-samus-speed.md` | Where Samus's frame goes in the castle, measured, and four passes of cuts (section 10, 2026-11-15: running and firing her full beam; Aria's cells read directly, check `samus-cells-mars-demo`). Among 00-06's skeletons she is still at about 70 % while firing at her fastest. |
| `m7-samus-freeze.md` | Samus's Ice Beam, Ice Missiles and Diffusion Missiles (and its flakes) freeze Aria's enemies by Fusion's own rules (2026-11-15): stopped, harmless, Fusion's frozen colours and flicker, eight seconds, solid to stand on and against, bosses never; measured against a Hornoad Fusion itself freezes on the station. Check `samus-freeze-mars-demo`. |
| `m7-samus-mode.md` | A playtest mode for Samus in the castle (2026-11-15, design): the start under her ship on the station, boarding and the ship's departure, the castle's start with Mina and Arikado, the way back through a conversation, and the castle's 115 pickups as Fusion's along vanilla Aria's progression (the placement table, approved by the lead); section 7: the start, the boarding, the departure and the castle's start as built (`make samus-mode`, check `samus-mode`). |
| `m7-samus-pickups.md` | The playtest mode's pickups as built (2026-11-15): every castle room pickup a Fusion item while she is the hero, in the mode's image only (`--samus-pickups seeds/samus-pickups.json`): made in place of Aria's, drawn with MARS's own item graphics in Aria's item-icon cache, taken by Aria's own contact rule, MARS's figures, Fusion's jingle through her bridge, Aria's item box, Aria's flag set; a canister's item comes out when she breaks it. The check `samus-pickups-mars-demo`, what was measured, the resources it takes and what is open (the palette row). |
| `m7-sixth-report.md` | The lead's sixth play report (2026-11-16) taken up item by item: her damage (beams x 2, missiles x 1/2), the departure without the station, the waterfall that needs the Gravity Suit, her shots on objects and boss parts with no HP, the Study's back-dash puzzle and crate, the Arena's elevator, her hurtbox; then what is not done and what was found (wrecking balls, chests, Graham, the true ending, Chronomage, Legion, the challenge room, saving after a warp, the Space Jump's sound, the jingle). |
| `m8-soma-mode.md` | A playtest mode for Soma on the station (2026-11-17, plan): his start at the castle's start with Mina, her question to the station, the ship back; the station's 17 ability spots as his souls (the lead's gate souls where the Samus upgrades they stand in for were) and its minor spots as the castle's own pickups in vanilla order; the gates, the hazards (Fusion's suit rates), his menu, the souls that must work, bosses; the pieces and the decisions for the lead. |
| `m8-orchestration.md` | The Opus 5.5 lanes on what remains of the Soma mode (2026-11-17): round 1 (lanes E engine, P pickups, B bosses and pads, then the integration), who may write what, the reserved RAM, round 2's order; round 3 on the lead's playtest notes, every lane in a worktree (10); which model does what from round 4 on (11). |
| `m8-soma-pickups.md` | The Soma mode's pickups (lane P, 2026-11-17): the approved placement table with the lead's two moves as `seeds/soma-pickups.json` (`tools/soma_pickups.py`), the build option `--soma-pickups` (`make samus-mode` has it); every station tank spot, data room, Core-X and event console gives Soma his things while he is the hero. The Quarantine Bay is Main Deck room 71; round 2 writes its tank into the loaded room so Malphas is taken there (12), and a new Soma walks the first slice by himself with keys, with what stops him listed by owner (13). Round 3 (2026-11-18): Grave Keeper out of the first canister into the last (14; the lead has since decided he owns it from the start, not built yet), Aria's item and canister pictures at the station's spots (15), a canister broken as Aria's with its souls flying into him (16), the walker's ledges and the walk on past Arachnus's arena (17). Checks `soma-pickups`, `soma-pickups-major`, `soma-quarantine-bay`, `soma-pickups-playtest`, `soma-walk`, `soma-pickup-pictures`, `soma-canister-break`, `soma-walk-ledge`. |
| `m8-soma-bosses.md` | The story's pads and bosses with Soma (lane B, 2026-11-17): a pad takes him only when he stops on it; the docking bay to the Quarantine Bay walked; Arachnus measured; the Charge Core-X and Zazabi fought and won with a provisional boss damage scale (`BOSS_DMG_OUT_K` 4, for the lead). Round 3 (2026-11-18, 8): Serris, Mega-X and the Wide Core-X fought and won as Soma (Mega-X is hurt only by a heavy weapon: for the lead). Checks `soma-pads`, `soma-boss-charge`, `soma-boss-zazabi`, `soma-boss-serris`, `soma-boss-megax`, `soma-boss-wide`. Round 5 (2026-11-19, 10): Nightmare, Ridley, B.O.X. 2 and the Omega Metroid (MARS's rule: hurt only after the SA-X's core X) as Soma; checks `soma-boss-nightmare`, `soma-boss-ridley`, `soma-boss-box2`, `soma-boss-omega`, `soma-boss-omega-vanilla`. |
| `m8-soma-weapons.md` | The castle's weapons on the station (lane W, round 2, 2026-11-17): every placed weapon drawn from Aria's own records, sprites, sheets and palettes (heavy weapons turned in software as Aria's affine sprite), then swung as Aria swings it: its animation by class and record, its attack box frame by frame, landing rules; blocks, hatches and Zazabi keep stage 4's reach for the lead to choose. Section 18 (2026-11-19): a heavy swing without a lag (the turn from IWRAM; the station's timing is Aria's, a lag only puts it behind). Checks `soma-weapon-gfx`, `soma-swing`, `soma-swing-reach` (each also `-mars-demo`). |
| `m8-soma-souls.md` | Every other soul (lane O, round 2, 2026-11-17): Aria's three soul tables, the 104 souls left surveyed by kind (figure, projectile, companion, body, station rule, no meaning; about 19 aw, ASSUMED), canister by canister in the seed's order; the stat yellow souls built (`src/soma/souls.c`); round 3 (2026-11-18): the first canister's red souls, the Bat, the Skeleton's bone and the Merman (5, 6). Checks `soma-souls-stats`, `soma-souls-red` (each also `-mars-demo`). Round 4 (7-13) and round 5: the red souls of round 5 (lane O, 14: thirteen souls, the songs, `reds_owner` for the SA-X's Soma; `soma-reds5`), the dive kick's beam blocks (10.1), the flag yellows, Peeping Eye, the held blue souls, Final Guard and Medusa Head (lane O2, 15-19; `soma-souls-yflags`, `soma-souls-blue`). |
| `m8-soma-engine-r3.md` | Lane E's round 3 (2026-11-18), the lead's playtest notes first: the back-dash cancelling a swing as Aria's does (1); his souls at a door (2) and the Slime hitting again 16 frames on (3); red souls' strength, the Winged Skeleton's spear one of Samus's missiles (4); his holding-up pose (5); a weapon's ATK read as a byte, proven (6); the Giant Ghost's and Mandragora's sounds (7); Aria's LEVEL UP sign (8); the walk's blockers 3-6 re-measured (9). Checks `soma-bdcancel`, `soma-souldoor`, `soma-slimehits`, `soma-redsouls`, `soma-uppose`, `soma-levelup` (each also `-mars-demo`). |
| `m8-soma-engine-r4.md` | Lane E's round 4 (2026-11-19): the Slime ending 64 px off the screen as Aria's (1), the spear's re-hit wait and Mandragora's measured (2), no damage numbers on the station (3), his speed through a vertical room change (4), and the engine notes of the lead's playtest as they land. Checks `soma-slimehits` parts E and P, `soma-faults` part N, `soma-vdoor`. |
| `m8-soma-engine-r5.md` | Lane E's round 5 (2026-11-19): he jumps out of a Samus Eater's pit as Samus does (1), his tiles by DMA and the charge and Gadora bots re-tuned, the heavy weapon's lag in the Novas' room measured (2), red souls at a door and UP+B at a soul's limit as Aria measured (3). Checks `soma-eater` (`-mars-demo`), `soma-cost` part T, `soma-souldoor` trials `bone` and `axe`, `soma-faults` part F. |
| `m8-soma-engine-r6.md` | Lane E's round 6 (2026-11-20): the back-dash as Aria (an air throw ends on its landing, which takes the back-dash and every key; round 5's ground-throw cancel gone) and the air throw's pose 49 (1, 3), Mandragora from a crouch as Aria (2; in a one-block tunnel the crouched swing: Aria throws no red soul from a crouch, all 55 measured, 2.4), lane O2's pose hook adopted (4), the songs on Aria's player 1 played and the Gladiator's landing song once (5); its playtest batch of 2026-11-21 (9-15): the dive kick's hard landing only from 9 kick frames as Aria's and the Giant Bat cutting it, the air slide by context, Mandragora's one-tile-gap throw again, Undine on moving water, the Hippogryph and the bat in water by Skula, the location banners' slot. Checks `soma-bdcancel` (air-throw and crouch trials), `soma-mandragora` part T, `soma-reds5e` S and G, `soma-souls-dk` L and C, `soma-water` S and U, `soma-fixes-1118` banner. |
| `m8-soma-x.md` | X parasites with Soma (lane X, round 3, 2026-11-18): Fusion's own choice of an X's kind made on his HP and MP read as her energy and missiles, so enemies drop green X for him (1); the Gadora's red X in Fusion's colours, OBJ row 2 given back while no soul borrows it (2). Checks `soma-x-kind` (`-mars`), `soma-x-red`. |
| `m9-soma-menu.md` | Soma's menu on the station in Aria's look (2026-11-19): START opens it, SELECT the station's map (UP+SELECT since `m10-doppelganger.md`); Aria's menu surveyed (its graphics, page maps, fonts, layout, controls, timings and sounds); the plumbing through Fusion's pause; the main page, SOULSET, EQUIP, ITEM USE and ABILITY drawn from Aria's ROM at run time; what is not yet as Aria; round 4 (section 7): Aria's item icons decoded and drawn, the opening's white flash gone, the status word; the old black-and-white page on R removed (section 8). |
| `m10-doppelganger.md` | The Doppelganger (lane D, round 4, 2026-11-19; our own code, the lead's "Write our own"): Soma's two sets A and B (souls, weapon, armour, accessory), castle and station; SELECT swaps, UP+SELECT the map, LEFT and RIGHT on his soul page; set B in his kernel record's status area, so a save commits it and a death, a Continue and a crossing keep it; Aria's SELECT, equip and soul-page routines read; the mark; what this lane took. Checks `doppel-castle`, `doppel-station`. |
| `m11-soma-elements.md` | The station's enemies' elements (lane R, round 5, 2026-11-19): Aria's weak and resist read in `sub_0806B7D8` and measured in the castle (x1.25 for a Slash-only weakness, x2 otherwise, half when resisted, a quarter of the HP for Curse); Aria's element bits ("Sword" is Slash) and which weapons and souls carry which; the lead's table by area, class and boss sprite id, and where Fusion's classes are; his swing, gun, red and blue souls, blasts and Zazabi through it; the effects and songs by its index; Milican's Sword freezes as the Ice Missile; checks `soma-elements`, `-b`, `-c`. |
| `m12-sax-soma.md` | A Soma in the SA-X's place (lane S, round 5, 2026-11-19; the lead: "Move like Soma"): while Soma is the hero the SA-X boss's first phase is a Soma recoloured, with the set he wears, moving as he moves; his weapon, his red soul (lane O's code through `reds_owner`) and Black Panther against him; defeated, Fusion's kneel, monster and Ice Beam Core-X. The frame time with two Somas measured on MARS (3). Checks `soma-sax`, `soma-sax-souls`. |
| `m13-charged-swing.md` | Soma's charged swing (lane C, round 6, 2026-11-20; the lead: "Let's try the charged swing", variant B1): Fusion's charge beam measured on Samus (64 frames, x5 a part, its sounds and glow); his count, the charged swing on the let-go (x3, the lead's) with any weapon, standing, in the air and crouched, no MP; Fusion's sounds and a glow fitted to her palettes; the item (his record's status byte +8, the Charge Core-X's spot, the castle keeping it); `soma_charged_strike()` for lane S, the multiplier for lane R. Checks `soma-charge`, `soma-charge-pickup`, `soma-charge-keep`. |
| `m14-randomizer.md` | The combined randomizer planned (2026-11-21): the lead's decisions, what exists, the work packages (logic, generator, crossings, swap, foreign items, patcher, web page, integration), round R1's lanes, the default goal from the books and Graham's souls to Chaos. |
| `m14-web.md` | The randomizer's web page planned (2026-11-21): the player's own ROMs checked and patched in the browser, nothing sent anywhere; Python by Pyodide; the seed code to share; the patcher's seed tables (W0, in R2); the page, its checks and release on Cloudflare Pages (R3); the lead's answers and what is open. |
| `m14-foreign-items.md` | Foreign items, the one item pool (round R1, lane F, 2026-11-21; the lead: "If Soma picks up a Samus item, that item simply goes into Samus's inventory"): `build_combined.py --one-pool`; a pickup always goes to its owner, through the foreign record of the kernel's shared block (version 2 in those images) where the picker's world has no place for the owner's state; the castle's block and Soma's record kept as one; Metroids count for go mode whoever takes them; "Samus: " and "Soma: " boxes. Checks `foreign-station`, `foreign-castle`. |
| `m14-swap.md` | Save rooms and the swap (lane S, round R1, 2026-11-21; the lead: a swap only in a save room, a dialogue in every save room): what a swap needs in each engine, measured (the records, the hero units built once per boot, each kind of save room, the escape's save pads); the swap built as a re-entry in place through the kernel (AD-32 (c)); Aria's statue dialogue "Save, or swap characters?" and its swap, built; the swap rule as seed data (`--swap-rule`); Fusion's station, the ship's three-way dialogue and saving during the escape, designed. Checks `swap-statue`, `swap-statue-never`. Batch 2 (9): the station swap, the statue kept after a save, the facing. Batch 3 (lane S2, 10): Fusion's "Save, or swap characters?" with Save / Swap / Cancel at the stations and Save / Swap / To castle at the ship after its refill; nothing offered from the destruct sequence to the Omega; the ship after the Omega flies to an arrival with `"commit"`, where the castle asks "Swap characters?" and saves with the hero chosen; `--ship-depart`. Checks `swap-station`, `ship-prompt`, `ship-landing`. |
| `m14-crossings.md` | The combined randomizer's crossings (lane X, round R1, 2026-11-21): the lead's default set (every Aria transition, the six numbered tubes, the six main elevators; 56 of the 66 ends) against `crossings/`; every default end walked both ways by both heroes (SP-24 proven for all 12 elevator ends after a hand-over from Aria); the link options of `tools/world_links.py` (presets `vanilla`, `sectors`, `default`, `all`; groups; pairings; the settings schema for the generator); the one-way castle neighbours of rule W8 and a data-only fix proposed; questions for the lead. Checks `x-aria-*`, `x-tubes-*`, `x-elevators-*` (each hero; the Fusion kinds also `-mars-demo`), `x-options`. |
| `m14-logic.md` | The combined randomizer's logic (lane L, round R1, 2026-11-21; the plan is `m14-randomizer.md`): Randovania's Fusion database (v12.0.0) and Fuse's graph logic converted to one graph format (ids, requirement expressions, owners), the capability tables per hero and world, the crossing ends on both graphs, the save rooms, the combined goal with its point of no return, the two-hero sweep with the save-room swap; the tests that reproduce Randovania's, Fuse's and `samus_random.py`'s own answers, and their mutations; the lead's questions. |
| `m14-seedspec.md` | The combined randomizer's SeedSpec (round R1, lane G, 2026-11-21): the generator's contract to R2's patcher (its JSON Schema), the generator as built on lane L's world and sweep (`tools/rando/gen/`: one pool, Graham's rolled souls, the swap-rule byte, the assumed fill from both starts with nothing needed behind the point of no return, the seed code, browser-safe core), its tests and mutations, and the lead's questions. |
| `m14-integration.md` | The integration of rounds R1 and R2 (lane I, 2026-11-21 and 22): the base's suite and images, each batch's merges and conflicts, where the lanes meet (the swap and the record sync, the hero record, the swap rule's encoding, L's graph and G's input, the crossings), RAM, sites and chip rows against the grants, the suite, the images' SHA-1s, the MARS budget, the first recorded seed, the known gaps. R2's batch 1 (section 5: lanes D, P, GF, X2): the shared block v3 kept once, `build_combined.py --seed-tables` for test images, the goal in every randomizer image, X2's ends against P's crossing table, 385 unit tests and 423 emulator checks, the images, seed 1. Batch 2 (section 6: GA, SX, P's follow-ups, D's rework): one implementation of the world calls, the landing at 05-07 with the arrival ids kept, both goal sides in `RANDO_OPTIONS`, D's fill by kind with P's unheld rule, the castle Charged Swing, 398 unit tests and 436 emulator checks, seed 1 with every location held. |
| `m14-patcher.md` | The patcher (round R2, lane P, 2026-11-22; `m14-web.md` W0): the seed region (`layout.json` `seed`, 0x097E0000-0x097F0000), its tables, defines and writers (`tools/rando/patch`, `TABLES`); the generated tables moved out of compiled code and the swap rule read from the header; one code bundle per release placed with no compiler; the image in pure Python; MARS's per-seed writes run in process (no rpds-py on that path); the header `AOF RANDO` / `AOFE` and `python3 -m tools.rando patch`; the randomizer image's composition and a seed's data (crossings, Soma's start, both pickup tables, the castle's entities); checks `rando-equal` and `rando-boot` with their mutations; what a seed asks that the image does not hold yet; the questions. |
| `m14-drops.md` | Enemy drops and what R1 left of the foreign items (round R2, lane D, 2026-11-22): drops by kind (the lead, 2026-11-22): each Aria enemy's soul drop an Aria soul at Aria's soul rate, its one or two item drop slots an Aria item or a Samus item at Aria's own chance of the slot (the seed table `drops`, `tools/rando/patch/drops.py`; the generator's fill by kind), the bosses' certain drops souls only, a Samus item at a drop taken once (the shared block's version 3 drops row, `kernel_drop_taken` / `kernel_drop_take`), each hero's first record at New whoever starts, Aria's own boxes for Samus (no "Soma: " prefix), the charged swing's box (station only), the castle table's canister broken by Soma, castle keycards, his pictures at station spots for Samus and a station soul canister broken by her shot, the Charged Swing at a castle pickup, the drains and a swap run on a one-pool image. Checks `drops-*`, `foreign-boxes`, `foreign-canister`, `foreign-keycards`, `foreign-drains`, `foreign-swap`, `foreign-pictures`, `foreign-canister-break`, `foreign-swing`. |
| `m14-goal-station.md` | The goal on the station side (round R2, lane GF, 2026-11-22): go mode on Graham and every Metroid (MARS's two go-mode reads pointed at a count that is 0xFF until Graham falls; the seed table `station_goal`, `tools/rando/patch/goal_fusion.py`); the kernel's world flags (`kernel_world_flags`, `kernel_world_set`, shared block v3); world flag bit 1 at the destruct sequence's banner; the station closed after it (every area connection leads back); the flight after the Omega with the station falling and bits 1 and 2; Mina's and Arikado's way back outside the playtest mode (`AOF_WAY_BACK`); the logic's mimic route without Soma's coloured souls; no swap from the mimic to the Omega (world flag bit 3); the Metroid message's total from the seed, and its "Defeat Graham." line while he is alive. Checks `goal-gomode`, `goal-destruct`, `goal-flight`, `goal-mimic`, `goal-way-back`, `goal-metroid-text`; the lead's answers to its three questions. |
| `m14-goal-castle.md` | The goal on the castle side (round R2, lane GA, 2026-11-22): the Ancient Books' text and Graham's three rolled souls from the seed table `castle_goal` (writer `tools/rando/patch/castle_goal.py`); Graham beaten with them equipped by either hero sets world flag GRAHAM (the kernel's `kernel_world_flags` / `kernel_world_set`, block version 3); Arikado's message in the true ending's scene; the sealed room before Julius (05-07: 05-05's hole and 05-07's ceiling closed) as the castle's point of no return, the ship's landing moved there; Samus against Julius and Chaos measured, her ending after Chaos repaired (`--goal`). Checks `goal-books`, `goal-graham`, `goal-seal`, `goal-julius`, `goal-ending`, `goal-finale-statue` (all `-mars-demo`). |
| `m14-sox.md` | The SO-X ending (round R2, lane SX, 2026-11-22; the lead's "larger idea" of 2026-11-21): measured first (Chaos's intro in Aria: 13 souls from Soma to the statues on Aria's homing rule, a picture only; the mimic fight's end on MARS: the Ice Beam Core-X's rest at the room's target and its flee; the Omega's SA-X entry and what the Omega reacts to); built: the steal (the core, at Fusion's own resting place, which Soma reaches from the middle platforms (from the floor with Malphas's double jump), holds him and takes 13 souls, then flees), the lock (his record's status byte +8 bit 1: no red, blue or yellow soul on the station, MP 0 in the castle), the SO-X at the Omega (his body recoloured, Lightning Doll, swiped), its burst into his souls, which fly back and do what Fusion's X does; the resources, the checks `sox-steal`, `sox-reach`, `sox-lock-castle`, `sox-omega`, `sox-omega-samus` with their mutations, and the lead's seven answers; the playtest image (`make sox-playtest`: the MARS demo image and a go-mode save a short walk before the mimic fight); the lead's answer 11 and two notes (12: the core rests low when he owns neither Malphas nor Hippogryph, the monster's head kept clean of the hit effects, the Omega hurt by every soul). |
| `m15-playtest-station.md` | The playtest batch after R2, lane PB (2026-11-22): Soma on the station in the randomizer's images: the slide only from Skeleton Blaze, the slide in the air and the Buer hop with it (`SOMA_OWN_MOVES`); no red soul from New (the opening's soul dropped, lane D's first record without it); every red soul's hit breaks missile blocks (`reds.c` `aria_box`, `wall_hit`; the Giant Skeleton's skull passed over a wall), and the logic counts every red soul with a hit as a missile; the hatch softlock not reproduced, with what was tried. Checks `soma-own-moves`, `soma-reds-missile-a`/`-b`, `hatch-turn-mars-demo`; four questions. |
| `m5-samus-castle.md` | Aria's OBJ palette rows measured; her body moved to row 1 so Aria's effects keep their colours; the candle research (not built); then the lead's play lists of 2026-11-13 and 14: her damage and defence, the Plasma Beam, Aria's hold on the player, the spikes and the hazard figure, why Death could not spawn (sections 11), what the rest of the list turned out to be (12) and Aria's four floor effects, two of which carry (13). Then the plays of 2026-11-14: the stairs jump (18), why no platform, gear or breakable floor held her (19), the scene damage and the beam's tiles (20-22), the great gear as Aria's third kind of floor (23) and the breakable floors, with every standable box 16 px too wide (24), and the shape of an Aria OBJ slot, which is why her shot graphics were writing over Aria's (25), the gear as the circle its own floor function describes, one-way as a platform is (26), the pixel of grace at her foot edges (27) and her body window out of Aria's slot 11 (28). Then the plays of 2026-11-15: walking on the gear and Fusion's rule for a one-way surface (29), only what Aria says may be hit (30), what the Garden platforms and the Chapel bells do beside Aria's own hero (31), the Screw Attack swallowing the spikes (32), her ledge grab on Aria's two kinds of ledge (33 and 35) what a hero has to cross to land on a one-way surface (34) each enemy's own hitbox (36), petrification (37), her foot over 06-10's hole (38) and the suspend as vanilla's one-shot restore (39); START after a death (40); then the lead's six of the evening: her shot graphics after a pickup (41), poison, curse and Aria's splash (42), the slowdown measured (43), her hang on off-grid ledges (44) and the railings measured (45). Checks `samus-ailments-mars-demo`, `samus-stone-mars-demo`, `samus-boxes-mars-demo`, `samus-ledge-mars-demo`, `samus-spikes-mars-demo`, `samus-bosses-mars-demo`, `samus-gears-mars-demo`, `samus-stairs-mars-demo`, `samus-plats-mars-demo`, `samus-scenes-mars-demo`, `samus-beam-mars-demo`, `samus-shape-mars-demo`, `samus-floor-mars-demo`, `samus-slots-mars-demo`. |
| `m5-samus-walls.md` | Aria's breakable walls read from the ROM and measured on its own hero; her weapons now break them the same way. Check `samus-walls-mars-demo`. |
| `m5-samus-water.md` | Aria's water measured on its own hero, and Samus's float: without the Gravity Suit she rests on a line under the surface as Soma does, with it she sinks to the floor; since 2026-11-15 Fusion's own underwater physics in Aria's water (section 5). Check `samus-water-mars-demo`. |
| `m5-station.md` | MARS's warp now lands in 1/41 (a seed change); Aria's hit reaction measured (no push on the ground, knocked back in the air); Malphas's bytes found. |

## The title screen (`design/m6-*.md`, 2026-11-15)

| Document | What it holds |
|---|---|
| `m6-title-screen.md` | The lead's picture as the screen's title, PRESS START blinking, and the files drawn over it dimmed in framed panels: the conversion to 240 x 160 and 189 colours (`tools/title_art.py`, `art/`), region `front_art`, the three layers, what `frontend-screen` judges pixel for pixel; then its music (6): a 50% roll between Fusion's and Aria's title themes, each played by its own game's driver from the kernel, frame for frame as the game's own title plays it (`frontend-music`). |

## Hero ports (`design/port-*.md`, same push)

Prototypes are test-only units under `src/kernel/testhooks/`; no default image includes them. Research documents
were checked by an independent agent and corrected in place; each ends with what it could not prove.

| Document | One line |
|---|---|
| `port-samus-proto.md` | The first Samus in Aria: Fusion's own Samus code runs inside the Aria engine with a small RAM swap around each call. |
| `port-samus-slot0.md` | What Aria's engine needs from its player entity, and a third hero in the player slot. |
| `port-samus-hero.md` | Samus as the only player in the castle: doors, enemy hits, a crossing; what fails (pause, death, a statue save). |
| `port-samus-moves.md` | Her other moves and her shots inside Aria. |
| `port-samus-slopes.md` | Exact ground for her on Aria's collision map: stairs within a pixel, 1:1 slopes not yet. |
| `port-samus-all.md` | The Samus prototypes merged into one unit. |
| `port-samus-gfx.md` | Drawing Samus in Aria from the Fusion half of the image; where it garbles. |
| `port-samus-hud-proto.md` | Her energy and missile count in Aria's HUD. |
| `port-samus-hud-items.md` | Study: her HUD, pickups, damage scale both ways and menu in the castle. |
| `port-samus-ram.md` | Every byte of RAM her code touches, and what Aria keeps there. |
| `port-samus-mars.md` | Census of everything MARS changes about Samus. |
| `port-samus-collision.md` | Her collision queries answered from Aria's map; corrects the old "42.7% off-grid" figure to 1.5%. |
| `port-soma-proto.md` | The first Soma in Fusion: new code replacing Samus's update; walk, jump, doors, hatch, damage, melee. |
| `port-soma-hero.md` | Soma drawn and animated as himself on the station, with his sword. |
| `port-soma-moves.md` | Crouch, slide, back-dash, double jump, ceilings, elevators and save pads. |
| `port-soma-weapons.md` | Three weapon classes and a thrown soul against Fusion's damage model. |
| `port-soma-all.md` | The Soma prototypes merged into one unit. |
| `port-soma-gfx.md` | Drawing Soma in Fusion from the Aria half of the image. |
| `port-soma-hud-proto.md` | His HP and MP in Fusion's HUD. |
| `port-soma-hud-menu.md` | Study: his HUD, menu, damage scale both ways and rewards on the station. |
| `port-soma-combat.md` | Study: Fusion's damage model, Aria's weapon classes, and a reduced Soma's scope. |
| `port-terrain-fit.md` | Both heroes' measured boxes and who fits through which boundary. |
| `port-hero-gates.md` | What each world asks of a visiting hero, by script over both ROMs. |
| `port-hero-state.md` | Where each hero's own state lives in the other world: the hero records and the shared block. |
| `port-hero-records.md` | The two hero records serialized and restored by real code. |
| `port-cross-sound.md` | Each game's sound driver plays the other game's sound effects; the hazards. |
| `port-xsound-proto.md` | The same through real code in a test unit. |
| `port-ram-watch.md` | Free RAM for each visiting hero, by page watch. |
| `port-mars-bounds.md` | What MARS does at the 17 sector boundaries, and which are passable with few items. |
| `port-world-map.md` | Marking boundaries on each game's map, and the shared world-graph page. |

## Research (`research/`)

| Report | One line |
|---|---|
| `00-gaps-and-contradictions.md` | Critique of reports 01-08: corrections (for example, an Aria decomp does exist) and claims still to verify. |
| `01-fusion-engine.md` | Metroid Fusion engine internals and reverse-engineering resources, including the `mf` decomp. |
| `02-fusion-randomizers.md` | Existing Fusion randomizers and open-world patches, chiefly MARS. |
| `03-aos-engine.md` | Aria of Sorrow engine internals and resources, including the `cvaos` decomp and DSVEdit. |
| `04-aos-randomizers.md` | Aria randomizers (fusecv's AoSR2 and others), Igavania randomizer techniques, player-character hacks. |
| `05-combo-precedents.md` | Combo randomizers and crossover hacks (SMZ3, OoTMM) and character-port precedents. |
| `06-gba-combined-rom.md` | GBA platform limits for one ROM holding two games: ROM space, switching, save and RAM handoff, OBJ and sound budgets. |
| `07-toolchain-build-test.md` | Toolchain, build pipeline, patch distribution and automated testing. |
| `08-content-and-mechanics.md` | Content inventory and movement and combat compatibility between the two games. |
| `09-diamondsoul-overview.md` | The lead's diamondsoul project: what it is, how it is built, what it learned. |
| `10-diamondsoul-aos-re-knowledge.md` | Aria reverse-engineering knowledge held in diamondsoul (still uses some Xanthus labels, pending Q11). |
| `11-diamondsoul-fuse-randomizer.md` | fusecv's randomizer and the engines diamondsoul wraps; what can and cannot be reused. |
| `12-diamondsoul-tooling-and-tests.md` | diamondsoul's toolchain, headless emulator runner and test infrastructure. |
| `13-rom-ground-truth.md` | Facts measured directly from both ROMs with `tools/romfacts.py`. Names a few addresses derived from fusecv's list (allowed since 2026-11-11). |

## Elsewhere

- `../README.md`: project overview, status, setup.
- `../CLAUDE.md`: working rules for AI agent sessions.
- `../tools/README.md`: build configuration, make targets, tools and emulator checks.
- `../THIRD-PARTY.md`: outside sources, licences and credits.
