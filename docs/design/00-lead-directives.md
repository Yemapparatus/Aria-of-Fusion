# Direction from the project lead

This file records what the project lead has asked for, in their own words, with the date. It outranks every other design document. Where a study or proposal conflicts with it, the study is wrong.

Lines marked **Reading** are the orchestrator's interpretation and have not been confirmed by the lead.

## Goals (2026-11-10)

> * Allow Samus as a fully playable character in Aria of Sorrow
> * Allow Soma as a fully playable character in Metroid Fusion
> * Randomize various features of both games. Connect the worlds together via area transitions, randomize the abilities, progression, enemies, etc.
> * Discuss potential most fun gameplay loops for this combined randomizer experience. How and when do you play as each character, what is the win condition, etc.

## One integrated world, no visible game switch (2026-11-10)

> I really ideally do not want to have to reboot games to have to switch off. I'd like the two games fully integrated, where you could walk right from Sector 1 through a side tube into the Dance Hall, just as an example

> A one second door transition would be more than fine

What this fixes:

- Crossing between the two games' maps happens by walking through an ordinary exit (a sector tube, a door, an elevator, a castle area boundary). The example given is a Sector 1 side tube leading into the Dance Hall.
- A crossing may take about one second of fade, like any door. It must not show a title screen, a logo, a save or load prompt, or a menu.
- Two engines switching under the hood during that fade is acceptable. A visible restart is not.

**Reading:** the two maps form one world whose areas interleave, so cross-game connections are the normal way to travel, not a handful of special portals.

**Reading:** one save file covers the whole adventure.

## Either character, either world, swap at any time (2026-11-10)

Asked whether the same character must always continue through a cross-world door:

> I haven't decided how to ideally handle character swapping, but I'd like it to be flexible, so either character can exist or swap between worlds at any time

What this fixes:

- Character and world are independent. Samus can be in the castle, Soma can be on the station, and either can be in their own world.
- The engine must be able to change the active character at any moment and place, not only at doors or save rooms.
- A crossing does not force a change of character.
- The rule for when a given mode allows a swap is deliberately undecided. The engine must not bake one in; design documents should lay out the options.

**Reading:** "at any time" is a capability requirement. Places where the incoming character physically cannot fit or survive (for example swapping to Soma inside a one-block morph tunnel) may refuse or defer the swap, as long as the behaviour is predictable. To be confirmed with the lead when the swap design is presented.

## One body (2026-11-10)

Asked whether swapping should default to one body changing in place or two heroes in separate places, after reading the gameplay panel's summary:

> One body

What this fixes:

- There is one player body in the world. Swapping changes who that body is, where it stands. Samus and Soma are never in two different places at once.
- The default design, the save format and the randomizer logic assume one body.

**Reading:** the two-body mode from the gameplay panel ("Separate Paths", with parked partners and park records) is not requested. Do not design or build for it unless the lead asks; do not spend save space or engine work on it.

## Licence: GPL-3.0 (2026-11-10)

Asked "May the project be licensed GPL-3.0 so it can build on MARS?":

> Yes, GPL-3.0

What this fixes:

- The project is licensed GPL-3.0. (The architecture draft recommends "GPL-3.0-or-later"; the lead approved "GPL-3.0". **Reading:** "or later" is acceptable; confirm before the LICENSE file is finalised.)
- The Fusion side builds on MARS (mars-fusion-asm and mars-patcher) and may use other GPL-3.0 sources such as Randovania's Fusion logic database.
- All of this project's source is published under that licence. Nothing without a compatible licence may be included: in particular no Fuse data, no Xanthus patches, no CopperSoul QoL templates.

## Four decisions (2026-11-10)

Asked four numbered questions (fusecv's pointer list; downloads; first playable changes hero at crossings; hardware), the lead answered:

> Fuse approves using pointers
> Downloads approved
> Approved
> Approved

What this fixes:

- **fusecv's Aria pointer list may be used.** The lead reports that Fuse (fusecv) approves this project using the relink pointer lists. This is relayed by the lead on 2026-11-10; there is no written quote or link on file. Building our own list is no longer on the critical path. **Still to confirm with the lead:** whether the approval covers including the list in this project's public GPL-3.0 repository (as opposed to using it at build time), and how fusecv wants to be credited. Until that is confirmed, read the list in place from the lead's diamondsoul tree and do not commit it.
- **Downloads approved** for what was listed: an ARM C compiler (the Arm GNU toolchain), the MARS release patch, and reference copies of the Fusion and Aria decomps. Anything else needs a new approval.
- **The first playable may change hero at crossings** (castle Soma-only, station Samus-only) as a temporary step until Samus can enter the castle. This is a staging concession, not the design: the destination remains one body, either hero anywhere, swap at any time.
- **Target: a 32 MiB ROM** for emulators and standard flashcarts.

## Answers to open questions (2026-11-11)

After the bootstrap report the lead was asked five numbered questions: (1) whether fusecv's approval covers publishing the list in the public repository, how fusecv should be credited, and whether the checksum and entry count of the list file may be committed; (2) GPL-3.0-only or GPL-3.0-or-later; (3) one adventure file or two; (4) once Samus can visit the castle, whether a crossing always keeps the current hero or hands over to the native hero where the visitor cannot go yet; (5) a room-edit budget for adding Fusion exits. The lead answered the first four and left the fifth blank:

> Fine to commit, credit as "Fusevc"

> 3.0 or later is fine

> Two ideally but one is fine if you need the space.

> Unsure yet

What this fixes:

- **fusecv's list may be committed.** The list, data derived from it, and the checksum and entry count stored in `layout.json` are fine to commit to this project's repository. This supersedes the earlier instruction to read the list in place and never commit it. (As of this date the build still reads it in place from the lead's diamondsoul tree; bringing a copy into the repository is a pending task.)
- **Credit.** The lead wrote the credit as "Fusevc". Elsewhere in this project the handle is spelled "fusecv". The spelling to use in credits is to be confirmed with the lead before it is published.
- **Licence: GPL-3.0-or-later.**
- **Save files:** two adventure files if they fit, one if the save space is needed.
- **Hero at a crossing, once Samus can visit the castle:** undecided. It stays a per-seed setting with no fixed default.
- **Room-edit budget for adding Fusion exits:** not answered; still open.

**Reading:** "Fine to commit" answers all three parts of the first question: publishing the list in the public repository, and committing its checksum and entry count.

## Credit spelling (2026-11-11)

Asked which spelling the credit should use, "fusecv" or "Fusevc":

> fusecv

What this fixes:

- The credit is **fusecv**.
- With the spelling settled, the list was brought into the repository the same day as `third_party/fusecv-relink/relink-data.json`, with a note recording the permission and stating that the file is fusecv's work and is not relicensed by this project. The build now uses that copy by default.

## Room edits approved; a crossing keeps the hero (2026-11-11)

Reminded that two questions were still open (a room-edit budget for adding Fusion exits, and which hero comes out of a crossing once Samus can enter the castle), the lead answered:

> Yes to the necessary room edit budget. Once Samus can enter the Castle, either character could come out of a crossing. A crossing doesn't necessarily swap characters

What this fixes:

- **Room edits are approved as far as they are necessary** to give Fusion enough exits for a well-connected interleaved world (converting lockable hatches, cloning tube rooms, Sector 1's missing candidates). "Necessary" is the limit: prefer data-only changes where they exist, and report what was edited and why.
- **From the moment Samus can enter the castle, a crossing keeps whichever hero walks into it.** Samus can come out into the castle as Samus, and Soma as Soma. The world no longer decides the hero. The "world decides" behaviour of the first playable ends at that stage.
- **A crossing is not a swap.** Changing hero is the player's action (the swap), not something a door does as a rule.

**Reading:** "doesn't necessarily" leaves room for a crossing to hand over to the other hero where the hero who walks in cannot exist on the far side yet (Soma walking onto the station before his port is built). Whether that case hands over or refuses the exit is not decided; the proposal on file is to hand over.

**Reading:** whether mixed elevator links (a Fusion elevator leading to an Aria doorway) are wanted was part of the same question and was not addressed; it stays open pending its spike.

## Overnight work on the first milestone (2026-11-11)

With the bootstrap finished and orchestration switched off, the lead asked for unattended work overnight:

> Commit changes. Go ahead and begin work on your next primary milestones. I'm going to bed and there's lots of usage left, so feel free to go for it until I return. I believe in you!

> You can orchestrate if you start building, whatever you think is best. Good night!

What this fixes:

- Work on milestone M1 could proceed without the lead that night, on a work branch, with multi-agent orchestration
  allowed for the building.

**Reading:** the permission to orchestrate was for that night's building. Day-to-day work stays ordinary single-agent
sessions unless the lead says otherwise.

**Reading:** nothing built that night settles an open question. The choices it needed are provisional and are listed
for the lead in `m1-shared-save.md` (the two-file save layout; a cold boot starts a new adventure until a front end
exists) and `m1-mars-base.md` (what an arrival's state is on MARS).

## Save points, two files, and how to build the front end (2026-11-11)

After the overnight report the lead chose the new/continue screen as the next piece:

> New/continue screen

Asked three questions with options, the lead chose:

- "What should Continue (and dying, and soft reset) bring you back to?"

  > Last save point

  The option read: "A statue or save-station save records both heroes and both worlds together. Continue, death and
  soft reset return to it; anything since is lost, as in both original games. A crossing does not save."

- "How many adventure files should the new/continue screen offer?"

  > Two

  The option read: "As built last night. It costs Fusion's own second backup copy of each save, which only matters
  if power is cut in the middle of a save."

- "How should I build this piece: with builder and verifier agents like last night, or on my own in this session?"

  > Builder + verifier agents

What this fixes:

- **One checkpoint for the whole adventure.** A save at a castle statue or a station save point records both heroes
  and both worlds together. Continue, death and soft reset all return to that save; play since then is lost.
- **A crossing does not save.**
- **Two adventure files** are confirmed, with the save layout built on 2026-11-11 (Fusion's own second backup copy
  of each save is given up).
- **The front end is the kernel's new/continue screen**, shown at power-on. This answers question Q4 of the
  architecture and confirms the earlier Reading that one save covers the whole adventure.
- The new/continue screen is built with builder and verifier agents.

**Reading:** "death returns to the last save" means the player is put back at the save point directly or through a
short kernel screen, never through either game's own title or file select. Which of the two is not decided.

**Reading:** dying before the first save of a new adventure starts that adventure again from its beginning.

**Reading:** the choice of builder and verifier agents is for this piece. Day-to-day work stays ordinary
single-agent sessions unless the lead says otherwise.

## The MARS patcher's Python packages approved (2026-11-11)

Told that the station is closed on both demos because MARS's per-seed patcher cannot run without two Python
packages, `jsonschema` and `frozendict`, which pull in four more (`attrs`, `referencing`, `rpds-py`,
`jsonschema-specifications`), all six to go into a git-ignored folder in the project, and that the alternative was
for our build to write a few MARS starting items itself, the lead chose:

> Approve the packages

What this fixes:

- **Those six packages may be downloaded** from PyPI into the project's git-ignored tools folder, to run MARS's
  patcher. They are pinned by file and SHA-256 in `third_party/mars-patcher-pydeps/wheels.json` and fetched only by
  `make mars-pydeps`. This answers that part of question Q2 of the architecture. Nothing else on Q2's list is
  approved by it.
- **The Fusion side gets its per-seed data from MARS's own patcher**, as the architecture intended, not from seed
  data written by our build.

## Crossings belong at sector and area boundaries; the hero ports come next (2026-11-11)

Told that the Sector 1 tube of the lead's first example is, in the original game, a late-game and one-way place on
the Fusion side, and asked whether to edit that room or move the demo's crossing to another exit, the lead answered:

> Don't get hung up on the example I gave of sector 1 leading to Dance Hall. It was just a throwaway example. Focus on bridging Fusion sector deviations and Aria area deviations. Whenever an area or sector changes, those are when switching between worlds should be viable. Also focus on getting Samus playable in Aria and Soma playable in Fusion

What this fixes:

- **The Sector 1 tube to Dance Hall pairing is not a requirement.** It was an illustration. No work is owed to that
  pairing as such, and the question of editing that tube room is dropped.
- **World crossings belong where a sector or an area changes.** In Fusion that is wherever the game moves between the
  Main Deck and a sector or between two sectors; in Aria, wherever the castle moves from one area to another. At
  every such boundary, crossing into the other world should be possible.
- **The work to focus on now, in the lead's order:** bridging those boundaries; then Samus playable in Aria and Soma
  playable in Fusion.

**Reading:** "deviations" means divisions: the boundaries between sectors and between castle areas.

**Reading:** "should be viable" means every boundary must be able to carry a crossing, so that a seed can choose which
ones do. It does not mean every boundary always leads to the other world.

**Reading:** the boundaries meant are the ones the games themselves have (inventory in `architecture.md` 7.1, taken
from both ROMs): in Fusion 17, namely 7 elevators (the Main Deck to each of the six sectors, and the Restricted Lab
elevator), 7 sector-to-sector tubes and 3 one-block passages between the Main Deck and a sector, 34 ends in all; in
Aria 16, each a one-screen transition room with a door to either side, 32 ends in all. Fusion's elevators are how that
game mostly changes sector, so they are included: this answers the open point on mixed elevator links (question Q3)
with "yes".

**Reading:** crossings at ordinary doors inside one sector or one area are not asked for. The engine need not turn
every Fusion hatch into a possible exit.

**Reading:** a boundary whose original rooms make it one-way or late-game (the Sector 1 tube is one) stays as the
original game built it unless the lead asks otherwise; the randomizer's logic will have to know it.

**Reading:** the seed generator and the rest of the randomizer come after these two pieces of work, not before.

## A one-hour push with agent teams, and heavy use of the laptop allowed (2026-11-11)

Asked whether to build the boundary work and the hero prototypes with agent teams again, the lead answered:

> Yes, I want you to push the agent teams as hard as you can for the next 1 hour. Work as hard as you can with no regard for token use

and, a few minutes into it:

> I'll allow heavy laptop usage, you are the only process on this device currently

What this fixes:

- For that hour, as many agents as could usefully work in parallel were to be used, without regard to token cost.
- For that push, the rule of one heavy local job at a time was lifted: several emulator sessions may run at once.

**Reading:** both are for that push. The standing rules (ordinary single-agent sessions unless the lead asks; one
heavy local job at a time unless the lead allows more) are unchanged. The number of emulator sessions allowed at
once is the configuration key `EMU_SLOTS` (default 1; set to 12 in the lead's local configuration for the push).

## The hero ports continue with agent teams (2026-11-11)

After the one-hour push (all 66 boundary ends working as crossings; first prototypes of Samus in Aria and Soma in
Fusion as test-only units), asked "Continue the hero ports with agent teams?", the lead answered:

> Yes, continue

What this fixes:

- The hero ports go on being built with agent teams.

**Reading:** no time limit and no "without regard to token use" was attached this time, so the work is staged with
builders and verifiers as before the push, not fanned out as widely as possible.

**Reading:** the lead's earlier words on the laptop ("I'll allow heavy laptop usage, you are the only process on this
device currently") are taken to still hold while this work runs, at a moderate setting (`EMU_SLOTS=8`), and to end
with it. The lead was told so and can say otherwise.

**Reading:** the decisions put to the lead after the push and not answered (which boundaries seeds should prefer,
passage arrivals without the Morph Ball, Soma's health on the station, Samus's damage scale in the castle) stay
open. The prototypes go on with provisional choices, recorded in the documents that make them.

## Any number of emulator copies (2026-11-11)

Told that the emulator limit had been set to eight for the hero-port stage, on a Reading of the lead's earlier
permission, and to say if that was wrong, the lead answered:

> You can run as many emulator copies as you want

What this fixes:

- **The rule of one emulator at a time is lifted.** Any number of emulator sessions may run at once on the lead's
  laptop. This replaces the Readings above that limited the earlier permission to the one-hour push and to a
  moderate setting.

**Reading:** "as many as you want" is bounded in practice by the machine's 16 processor cores; the local setting is
`EMU_SLOTS=16`. The 60-second limit on a single emulator session and asking before very long runs such as coverage
tours are separate rules and still stand.

## A demo world both heroes can roam; the lead's own play report on the heroes (2026-11-11)

After the stage that made either hero playable in either world (New asks SAMUS or SOMA), asked "Run the next stage:
a demo world both heroes can roam, plus the worst hero faults?", the lead answered:

> Yes, run it

and then, having played the demo, added:

> Other hero faults I noticed:
>
> * Samus's weapons don't function in the castle except for the Beam. Screw attack appeared but with funky graphics,
>   but didn't seem to deal damage. Bombs were corrupted and non effective, power bombs and missiles seemed unfireable
> * Soma has no end lag when swiping the knife while walking, he continues walking in a funky kinda moonwalk. Trying
>   to fire a red soul in the station fired a missile instead, and his MP count still corresponded to missiles.

What this fixes:

- The next stage: the demo's links and starts are redone so that both heroes can roam both worlds, and the worst
  faults of the visiting heroes are repaired.
- **Samus in the castle must have her whole kit, not only the beam:** missiles, bombs, power bombs and the Screw
  Attack must fire, be drawn properly and hurt enemies.
- **Soma on the station must swing as he does in the castle:** a swing on the ground holds him in place until it
  ends (no sliding walk). **A red soul is a soul, never a missile**, and **his MP is his own**, never a missile
  count.

**Reading:** the stage is built with agent teams, as the two stages before it (the lead was told the last one took
twelve agents and two hours when asked).

**Reading (provisional rule for pickups, not the lead's words):** nothing a hero collects is lost. A thing collected
in a world goes to the hero it is made for, whoever touched it: station tanks, abilities and ammunition expansions
go to Samus's kit; castle items, gold, souls and experience go to Soma. Drops that refill (X parasites, hearts)
refill the hero in play. This replaces the earlier provisional rule under which a visitor's finds were thrown away
or handed to the host's vitals. To be confirmed by the lead.

**Reading (provisional):** while Samus plays the castle, the screen shows her own figures (her energy as on the
station, not a doubled number), and the pause screen does not present Soma as the hero in play.

## A repair pass on the slow motion and the faults the verifiers found; four of the open decisions (2026-11-12)

After stage 4, asked "Run a repair pass on the slow motion and the other new faults?", the lead answered:

> Yes, with agents

Then, asked four of the open decisions of `docs/design/m3-heroes.md` section 8 (the options offered are in square
brackets where the lead picked one):

> Samus can't break castle candles today [...]. Should she break candles and take what drops?
> **[Yes, she breaks them]**

> In the MARS demo, "Warp to start?" [...] What should it do? **[Warp to Sector 1's lift room]**

> Soma can't climb back out of Sector 1's room 1/0 [...]. How should he get out? **[Read his double jump]**

> On the station, an enemy Soma stands inside hits him again every second [...]. What should happen?
> "I need clarification. Does a hit still knock Soma back? Like if he gets hit while he's in the air? If so, maintain
> Aria behavior, if not, add a push"

What this fixes:

- The next piece is a repair pass with agents: the castle's slow motion while Samus fights first, then the faults
  listed in `m3-heroes.md` section 5 (items 1 to 10).
- **Samus breaks candles** in the castle with her weapons and takes what they drop (hearts refill the hero in play,
  as the pickup Reading of 2026-11-11 says; gold goes to Soma's block).
- **MARS's "Warp to start?"** in the MARS demo puts the hero in play in Sector 1's elevator room 1/41, inside the demo
  world, instead of the Main Deck's docking bay.
- **Room 1/0:** no room edit; Soma's double jump is read from his record. A Soma without the double-jump soul can
  still be caught there (on the MARS demo the warp above is his way out).
- **Soma being hit on the station:** measure what Aria does to Soma when he is hit (on the ground, in the air, by
  contact and by a projectile). Where Aria knocks him back, the station does the same; if Aria never moves him, a
  push is added on the station so that he cannot stand in an enemy and be hit again and again. **Superseded the same day by
  the next section: no push is added.**

**Reading (not the lead's words; to be confirmed):** the lead's "maintain Aria behavior" is read as a rule for Soma
on the station generally: where Aria has a behaviour for him, the station copies it. So UP+B with no red soul
swings his weapon as Aria does (decision 14 of `m3-heroes.md` section 8); UP on an elevator platform still rides. **Confirmed
by the lead in the next section.**

## Soma on the station behaves as he does in the castle (2026-11-12)

Told that the station builder would measure Aria's hit reaction and add a push where Aria never moves Soma, the lead
answered:

> Soma's station behavior should match his castle behavior. If a castle hit doesn't move him, the equivalent station
> hit shouldn't either

What this fixes:

- **No push of our own.** Each hit Soma takes on the station does what the equivalent hit does in the castle: where
  Aria moves him, the station moves him the same way; where Aria does not, the station does not, even if an enemy he
  stands in hits him again after each period of invincibility (Aria's own behaviour). This replaces the "add a push"
  part of the section above.
- **Soma's station behaviour copies his castle behaviour** generally, which confirms the Reading above: UP+B with no
  red soul swings his weapon as in Aria.

## The lead's second play report, on the short repair pass's demo (2026-11-12)

The lead played the demo images of commit 0cb1485 and wrote, "(Not in order of priority)":

> Samus in Castle:
>
> * All damage values read as 1 when attacking enemies
> * Soul canisters and candles can't be broken
> * Strange collision with stairs, stairs also cancel a shinespark.
> * Noticeable slowdown
> * No Samus portrait in pause menu
> * No functioning suspend feature
> * No ability to access Samus's pause menu from castle
> * Samus knockback in the castle seems unusual. She receives knockback in the air, but the horizontal momentum seems
>   to be cancelled early. Is that regular Fusion behavior or something you did?
> * Strange bug when entering the room that precedes the Creaking Skull boss room. Samus seems to take damage and be
>   knocked back immediately upon entering the transition, even though there's no enemy there. This happened at
>   multiple horizontal screen transitions.
> * Goofy behavior regarding diffusion missiles. If the player attempts to charge a diffusion missile, it won't charge,
>   however if they keep holding R after firing a missile, then the diffusion missile will charge, however the
>   charging sprite doesn't stay on Samus's arm cannon, it remains floating in the room wherever it started, and the
>   audio for that subsequent missile is incorrect when fired.
> * Samus can't break hidden walls in the castle
> * Samus can't stand on the boat in Reservoir
> * No water collision or gravity suit interactions - Samus should float like Soma without gravity suit, with it she
>   should sink like Soma does with Skula.
>
> Soma in the Station:
>
> * Soma's moves in the station seem quite loud compared to Samus
> * Can't access Soma menu while on station
> * Elevator floor panel not visible during travel
> * Odd physics with hatch movement, I moved too quickly after a hatch and got trapped between and softlocked
> * Need a better representation of damage being dealt by Soma to station enemies
> * Would be easier if test Soma had all abilities, like Samus does.
> * Movement directly following unpausing had Soma briefly slide across the ground

What this fixes:

- These are faults to repair, one at a time in lean single-agent sessions (the lead asked on the same day to cut
  usage hard). The list above is the backlog; `docs/design/m3-heroes.md` section 5 points here.
- **Samus in water** (the lead's rule): without the Gravity Suit she floats as Soma does without Skula's soul; with
  it she sinks as Soma does with it.
- **Reading (to be confirmed):** the demo's Soma starts with every ability soul, as the MARS demo's Samus starts with
  her whole kit. This needs his ability souls read from his record on the station (the double jump first).
- **Reading:** "Can't access Soma menu while on station" and "No ability to access Samus's pause menu from castle"
  ask for each hero's own pause menu in the other world; Soma's menu on the station and Samus's in the castle are
  wanted, not only the host's menu re-labelled.

**Addendum (2026-11-12, later the same day).** The lead added, relayed by the coordinating session:

> Just noticed Soma's backdash in the castle is pretty broken too. There's no sound, you can't jump cancel it, and
> the animation is missing something

What this fixes: Soma in his own world must behave as in vanilla Aria. First measured against plain vanilla Aria of
Sorrow with the same keys; repaired only if our image differs (a native regression). Measured the same day
(`m3-heroes.md` section 5): our castle Soma does what vanilla's does, frame by frame, sound and afterimages included;
a new Soma has no back-dash in either (it needs an ability soul). **Reading (to be confirmed by the lead):** the faults
seen are the station's back-dash, which lacks Aria's sound, jump cancel and animation.

**Addendum (2026-11-12, later the same day).** The lead added, relayed by the coordinating session:

> We'll test the rest of Soma's movement abilities once we get a 100% Soma to test

What this fixes: New as SOMA in both demos starts with a 100% Soma, as the MARS demo's Samus starts with her whole
kit; his ability souls are read from his record on the station as Aria reads them (the double jump at least), proved by
climbing out of room 1/0; `m3-heroes.md` section 5 lists which ability souls work on the station.
**Reading (to be confirmed by the lead):** "100%" is taken as every soul owned once (bullet, guardian, enchanted,
ability) and every ability soul switched on; his level, HP, MP, items and equipment stay Aria's new game, and New as
SAMUS is unchanged. On the station a Soma without the souls keeps the back-dash and slide every visitor is granted.

## The station's back-dash, slide and Hippogryph together; blue movement souls later (2026-11-12)

Told that the station's back-dash (no sound, no jump cancel, the walk stop's drawing) was the natural next piece, the
lead answered:

> That sounds good. If you're working on the station backdash, it might be efficient to focus on the slide and
> hippogryph as well. They might be similar. We'll have to attend to the blue movement souls later.

What this fixes:

- One piece: Soma's back-dash, slide and Hippogryph high jump on the station copy Aria's (motion, animation and its
  afterimages, sound, what cancels them), measured in vanilla Aria first. Hippogryph needs its soul from his record
  (ability bit 4), as the double jump does.
- The blue (guardian) movement souls are a later piece, not this one.

## The order of the next pieces (2026-11-12)

Offered a list of what was left (Soma's fall at the top of a jump; on the station the slide after unpausing and his
loud move sounds; Samus's knockback in the castle, measured against Fusion first; the larger Samus faults in the
castle; each hero's own pause menu and the suspend; the blue movement souls later), the lead answered:

> Proceed in that order

What this fixes: the queue, one piece at a time, each measured against its own game first, committed and reported:
1. Soma's fall at the top of a jump on the station; 2. the slide after unpausing and the loudness of his move
sounds; 3. Samus's knockback in the castle (Fusion's own first); 4. the Samus faults of the second play report
(candles and soul canisters, stairs and the shinespark, the slowdown, damage numbers, water and the Gravity Suit,
hidden walls, the boat); 5. each hero's pause menu in the other world, and the suspend; the blue movement souls after.

## Samus on Aria's stairs: snap to Aria's floor; her shinespark as on the station (2026-11-12)

Offered four ways to repair "Strange collision with stairs, stairs also cancel a shinespark" (switch on the built
centre option; present Aria's stairs as Fusion slopes; snap her feet to Aria's floor after her physics, with stair
cells no wall to a sideways move; measure the shinespark against the station first), the lead answered:

> Third option, but yes, match shinespark behavior to the station

What this fixes: on the ground in the castle her feet follow Aria's exact floor under her centre after her own
physics (within a step), and a stair cell is no wall to her sideways movement. Her shinespark at stairs behaves as her
shinespark does at the station's slopes: measured there first, then copied.

## The lead's third play report; water and the Gravity Suit next (2026-11-13)

The lead played the demo images of commit 50e5532 (the slowdown's IWRAM pass) and wrote:

> Samus feels great now, nice work. There were still some small issues:
>
> * Samus still can't break canisters
> * Samus still couldn't break some larger candle types in Top Floor particularly
> * Samus's damage values still have no stat scaling and don't seem to respond to enemy Def stats.
> * Weird interaction with Graham hitbox. He was hurtable right when his fight started, but then not after.
>
> For Soma:
>
> * Hippogryph works but not quite correctly. Soma doesn't bonk his head on ceilings correctly, and it appears he
>   doesn't get a Hippogryph refresh in midair, when he should, just as he does in Aria.
> * It also looks like Winged Skeleton is the only red soul to work on the station so far. I swapped to Skeleton and it
>   didn't function. We'll need access to the Aria pause menu from the station (and the Fusion pause menu from the
>   castle) in some way. We'll also have to get every soul working. Blue souls don't seem to function, and I tried the
>   succubus yellow soul and it didn't work either.
>
> You can go ahead on gravity and water now

What this fixes:

- **Next:** water and the Gravity Suit for Samus in the castle (the rule of 2026-11-12: without the suit she floats as
  Soma does without Skula's soul; with it she sinks as Soma does with it). Then the rest of piece 4 (hidden walls,
  the boat) in the order of 2026-11-12.
- **Reopened from piece 4:** soul canisters, and the larger candles (Top Floor) are not broken by her; her damage must
  follow Aria's own damage rule (her attack against the enemy's DEF, as Soma's), not a fixed number; Graham can be
  hurt by her only at the start of his fight.
- **Soma on the station:** Hippogryph must stop at ceilings and refresh in mid-air as in Aria; every soul must work on
  the station (red, blue and yellow), not only Winged Skeleton.
- **Pause menus:** each hero's own pause menu must be reachable in the other world ("in some way": Aria's from the
  station, Fusion's from the castle). This is piece 5, already in the queue.
- **Reading (to be confirmed by the lead):** the reopened Samus items and the Soma items are a backlog after piece 4,
  in the order above; "every soul working" on the station is a piece of its own after the pause menus, since soul
  selection needs Aria's menu.

## Samus keeps her land speeds in water (2026-11-13)

Asked, after the water piece was built, whether her movement should also slow under water the way Fusion's own water
slows her (two thirds gravity, three eighths of the fall cap, half the horizontal acceleration, no Speed Booster), the
lead answered:

> Leave land speeds

What this fixes: in Aria's water Samus walks, runs and jumps at her land speeds; only the float is Aria's (she rests
on a line under the surface without the Gravity Suit, and sinks with it). Fusion's `gSamusPhysics.slowed` is not
switched on in the castle. `docs/design/m5-samus-water.md` section 4 is settled, not open.

**Superseded on 2026-11-15** ("Fusion's underwater physics", the last section below): Fusion's own underwater
physics are switched on in Aria's water.

## Her shots and walls: Wave through, the rest stop, and the hits still count (2026-11-13)

Told that her shots pass through the castle's walls, the lead answered:

> Samus's full kit includes Wave beam which is supposed to pass through walls however if wave beam is not equipped,
> shots should collide with walls and stop. I think these collisions should still contribute to breaking walls though.

And, the same night:

> I'm headed to bed, continue working reported issues regarding Samus in the castle, slowly, one at a time, keeping
> usage low. I'll report in the morning to test everything you've completed, including the breakable walls

What this fixes:

- In the castle her shots must meet Aria's terrain: a shot stops where a wall is, unless the **Wave beam** is
  equipped, which passes through as it does on the station. A shot that stops on a **breakable** wall must still take
  its HP, so a kit without Wave can break walls too.
- Overnight: the reported Samus-in-the-castle faults, one at a time, in small runs, each committed with its own check;
  the lead tests the lot in the morning.

**Addendum (2026-11-13), the lead on the images of 56ec8b7:**

> From what I can tell, the beam behavior regarding walls seems to be correct now. Wave beam passes through, but
> contacts the wall when disabled, what do you see that remains to be fixed there?

What this fixes: the stopping half of the rule is settled, and the session's own claim that it was unfinished was a
bad measurement (`m5-samus-walls.md` 5). The half that was really missing, a stopped shot still taking the wall's HP,
was built on being asked: with Wave cleared her shots stop at the wall and break it in the same four hits as Soma's
swings.

## Where the canister is, and what the castle's larger breakables are (2026-11-13)

Asked which room they had seen a soul canister in, the lead answered:

> Non-randomized, there's always a grey soul canister for Gravekeeper located in the merman room with the water, one
> room after the first Castle Corridor room.
>
> There are a bunch of large "objects" that are breakable and act as candles in the first bottom room of Top Floor, and
> I also encountered a very large "triple candle" higher up in Top Floor that wasn't currently breakable

And, testing the night's work:

> * Flames in merman room by canister still not breakable
> * Breakable walls break now but there's no sound of them cracking or any indication that the initial hits do anything

What this fixes (`docs/design/m5-samus-walls.md` sections 6 and 7):

- The canister is the one in **00-05**, the pool room with the mermen. It is a room entity of **type 4**, a pickup,
  which is why the unit's breakable pass never saw it: pickups live in Aria's own pool of slots, not in the room-entity
  slots. Her weapons now break it through a gate on its own update, and Aria's own routines give the soul.
- The room's "flames" are its two **wall torches** (special object 15) and the Top Floor's large objects are
  **special object 14**; both ask the same drop routine a candle does. Her weapons now break both: 357 torches in 74
  rooms and 374 large candles in 144 rooms of the castle.
- A breakable wall's first three hits must be felt. Aria throws debris and plays a cracking sound on each of them, and
  her shots were taking all four of its HP within a few frames of the first shot, so neither was heard or seen: a hit
  is now counted once per shot (as one swing of Soma's is one hit) and each hit makes Aria's own debris.

## The pause menu first (2026-11-13)

Told what was left for Samus in the castle (her shots and walls, Graham's hitbox, the railing of 00-04, the pause
menu and the suspend, the diffusion missile, the Reservoir boat, her kit's gaps), the lead answered:

> Pause menu first, then proceed with the rest of your list

What this fixes: piece 5 of the order of 2026-11-12 is taken up now, the castle side first. Built the same day: her
own kit on the status page in place of Soma's STR, CON, INT, LCK, ATT and DEF (`m4-samus-life.md` 5). Still open
there: her portrait (the panel is blank), the suspend (below) and Soma's own menu on the station.

**The suspend, measured (2026-11-13).** Aria's suspend is the **SLEEP** entry of its pause menu, and this image
refuses it on purpose, because the slot it writes is the save layer's live copy and it returns to the title. Vanilla
Aria refuses it too until the player has saved in a save room, with its own message. Giving it back needs a decision
from the lead: either SLEEP writes the kernel's checkpoint wherever she stands (a save-anywhere, which changes the
game's save rule), or it writes a one-shot state the kernel's Continue consumes, as vanilla's suspend is consumed on
load (faithful, and more work: the kernel would hold a suspend state beside the checkpoint).

## The suspend is a one-shot resume; and why the castle's menu is Aria's (2026-11-13)

Asked what SLEEP should do in the adventure, and told what the castle's pause page now shows, the lead answered:

> One shot resume. However I'm not sure about that pause menu implementation? Is it not possible to simply access the
> actual Fusion menu with toggles while in the castle?

What this fixes:

- **The suspend is a one-shot resume.** SLEEP writes a state the kernel's Continue resumes and then consumes, as
  vanilla Aria's suspend save is consumed when it is loaded. It is not a save point: the checkpoint a statue or a
  station save made stays where it was. To be built.
- **The toggles are now in the castle's own page** (`m4-samus-life.md` 5): LEFT and RIGHT walk a marker over her
  twelve abilities and SELECT switches one on or off, because Aria's status page ignores those three keys (measured).
- **Fusion's own menu cannot be opened in the castle.** *Corrected the same day by the lead:* "the MARS build of
  Fusion we are using does include equipment swap built into the equipment menu now. It functions similarly to Zero
  Mission or the debug menu." So the toggles do exist on the station, in MARS's own status menu (its changelog,
  "Added: Equipment enable/disable functionality to the Samus status menu"); what has none is *vanilla* Fusion,
  whose status screen only draws (`mf src/status_screen.c`) and whose toggles are in its debug menu
  (`src/menus/pause_debug.c`). What still holds is that its pause screen cannot run in the castle: it rewrites
  nearly all of VRAM
  (BG tiles at 0x06000000, minimap tiles at +0x8000, 32 KiB into OBJ at +0x10000, tilemaps at +0xC000 to +0xF800)
  and uses EWRAM scratch at fixed Fusion addresses (0x0201C000 for 32 KiB, 0x0200F800, 0x02010000 and the minimap
  buffer), which in the castle hold Aria's live world: entities, the room, the save layer's live copy. Nothing on a
  GBA can hold a copy of that while the menu runs. It could only be done the way a crossing is done - write the live
  copy, hand over to Fusion, run its menu, boot Aria back - which costs a fade each way and reloads the room (its
  enemies return to their spawns), and its map page would show the station, not the castle. So the castle keeps
  Aria's menu with her own page in it; the station keeps MARS's menu, which already has the toggles, and will get a
  Soma page beside it.
- **Her page now follows MARS's own record of what she owns** (`PermanentUpgrades`, Fusion IWRAM 0x0300003B), so it
  shows and switches only that, as MARS's menu does. Her kernel record does not carry those bytes yet, so after a
  death, a Continue or a cold boot the page falls back to showing all twelve (`m4-samus-life.md` 5).

## The fourth and fifth play reports: the portrait, and seven more (2026-11-13)

Testing the images of `d03d3f9` (and the MARS correction above), the lead wrote, in several messages:

> * The beam seems to retain a blue sort of wave sprite when all beams are turned off, it should resemble the basic
>   base beam.
> * Diffusion missile charge doesn't seem to function under any settings.
> * Can you make a little Samus portrait for the image to complete the pause menu?

> Also I think we're going to need to work on damage scaling. A single shot from the basic beam seems far too
> powerful compared to the starting Soma knife at level 1

> Another issue for the queue. There's some weirdness occuring when trying to jump while standing on stairs,
> sometimes she doesn't really jump

> Also, Samus isn't immobilized during cutscenes
> Additionally, I just had an odd glitch where I was speedboosting through the Castle Corridor and I was moving rooms
> and killing enemies so fast that some strange graphics got overwritten onto the screen

What this fixes:

- **Built the same day: her portrait** (`m4-samus-life.md` 5), a drawing of ours in the page's own colours.
- **Built the same day: her shot's sprite follows the switch.** Its tiles were loaded once at her arrival, so
  switching the beams off left the old picture; a switch now asks for them again (`m4-samus-life.md` 5).
- The rest are the queue, in the lead's own words, to be taken one at a time: the diffusion missile's charge (also in the second report); the damage she deals against Soma's own
  at level 1 (the scale `s` of `port-samus-hud-items.md` 3, which the study already called "not sane late in the
  game"); jumping on Aria's stairs; her body during Aria's cutscenes; and the graphics overwritten while she boosts
  through rooms killing enemies.
- **Reading (not confirmed):** the damage item is a decision about numbers, not only a repair - what a basic beam
  should take from a castle enemy against Soma's knife at level 1 - so the lead may want to set the figure.

## What a hazard costs her (2026-11-13)

The lead, after her suits made spikes do 1:

> Just make the hazard do 60 damage with Fusion suit and reduce damage by 20 for each suit

What this fixes:

- **Built the same day.** A hazard costs her **60** energy in the Fusion suit, **40** with either Varia or
  Gravity and **20** with both. That is the energy she really loses: it goes past Aria's defence step and past the
  halving of decision H4, while Aria's own knockback, damage number and death test still run on it
  (`m5-samus-castle.md` 10.1, check `samus-spikes-mars-demo`). Aria's own hero is untouched: the same spike takes
  35 off him.
- **A reading of mine was wrong and is retracted:** the clock tower's 55-damage hits are the room's Harpies, not
  its spikes, which take 35. That is what made the spikes look as though they ignored defence.

## Aria's spikes hurt her (2026-11-13)

The lead, playing: "Samus doesn't respond to spikes, she phases through" (with "Breakable floor above spikes
doesn't respond to Samus" and "Clock tower gears don't move Samus when she stands on them").

What this fixes:

- **Built the same day.** Aria carries a floor effect in its collision byte, and three of its four types are
  spikes; the bridge that answers Fusion's terrain questions for her dropped those bits. She is now hit by Aria's
  own `DamagePlayer` with the attack it uses on its own hero (23), once every 50 frames, which is Aria's own
  cadence; her defence, her suits, the halving and the damage number all follow (`m5-samus-castle.md` 10, check
  `samus-spikes-mars-demo`, breakage `none`).
- **For the lead to weigh:** with both suits her defence is 51 and a spike then does 1, because the attack of 23
  doubled is under it. That is the flat-defence model working as agreed, but it does make the suits near-immunity
  to spikes; say if they should ignore part of it.
- **Not fixed by this:** the breakable floor above the spikes, and the clock tower's gears, which carry Aria's own
  hero because its code rides a moving entity. Neither is a collision-byte effect.

## She obeys Aria's hold on the player (2026-11-13)

The lead, playing:

> I made my way down to the Reservoir, took the warp back to Corridor, talked to Mina for a heal, and then tried to
> use the warp in Corridor again, and it wouldn't respond to my up input

and, in the report before it, "Samus is not immobilized during cutscenes".

What this fixes:

- **Built the same day.** Her update read Aria's **raw** key words; Aria's own hero reads the **player's** key
  words, which everything that takes the hero out of the player's hands -- a conversation, a cutscene, a warp, a
  save, a room change -- zeroes for as long as it lasts. So she walked through all of them, and a sequence that
  waits for the hero to stay put waits for ever. She reads the player's words now (`m5-samus-castle.md` 9, check
  `samus-life` S3, breakage `raw-keys`). Measured: with RIGHT held through a save, she used to walk off the statue
  (room x 118 to 200) and now does not move at all.
- **Not the same fault:** a save point answers UP once and then leaves the room until it is entered again. That is
  **plain vanilla Aria's own behaviour**, measured on the lead's own ROM, and our image does the same for both
  heroes. If saving stayed dead after leaving the room and coming back, that is a separate fault still to find.

## The Plasma Beam goes through what it hits (2026-11-13)

The lead, on the beams:

> I think something has gone wrong with the formula regarding the Plasma beam. The rest of the beam upgrades grant
> a flat damage upgrade, and don't phase through enemies. Plasma beam does phase through enemies, but it then does
> per-frame damage, so larger enemies take more damage. Can you fix this?

What this fixes:

- **Built the same day.** The unit decided what goes through by the projectile's type; MARS decides it by whether
  the Plasma Beam is owned, and all its beams are one type, so on a MARS base her plasma went through nothing
  while MARS's own reduction of the charged shot -- which exists because it goes through -- was still applied. A
  shot that goes through now hurts every enemy it is inside and keeps hurting them while it is inside them, so a
  larger enemy takes more (`m5-samus-castle.md` 8.1, check `samus-damage-mars-demo` P, breakage `nopierce`).
- On a vanilla base the plasma and the wave shots go through, which is what vanilla Fusion itself does.

## Her damage: her own pickups, never Aria's levels; the suits are her defence (2026-11-13)

The lead, on how Samus should grow:

> My best guess is to have Samus ignore traditional Aria style experience and leveling. The randomizer is going to
> mix-in the various armor, weapons, and accessory pickups with missile, energy, and power bomb tanks, as well as
> the upgrades for beams, missiles, and movement. We will work this out logically, the same way the MARS rando
> functions.

On the beam's own figures, correcting a reading of mine:

> It's not 3 beams at once. It's 1 beam by default, 2 with charge beam, and 3 with wide beam and above

On what to build, after the numbers were put to them:

> For defense, that sounds good. For offense, I like those final numbers, but I don't really like the idea of
> summing the projectiles to one hit, or putting in an artificial cooldown. I think if Samus's damage numbers are
> doing 1dmg sometimes with the weakest beam, that's ok. As she's in a position to fight effectively via range, and
> she should have other options, missiles, bombs, screw attack, etc, or dodging, instead

and on the suits:

> In regards to defense, I think we ideally want to try and match the Fusion approach, where the Varia suit and
> Gravity suit change the damage modifiers of all the enemies. We don't need to write custom damage modifiers, but
> each suit should probably come with a boost to Samus's defense stat

and, on the two suits:

> Varia and Gravity should each be an independent +20 in the rando

What this fixes:

- **No levels for Samus.** Her power comes from her own pickups and nothing else. Aria's experience still flows
  into Soma's block when she kills (it is one body and one world), but it never raises her damage. This also makes
  the seed logic possible: a randomizer can reason about "has missiles", not about how much the player ground.
- **Each projectile is its own hit.** No summing a shot's beams into one number and no cooldown of ours. A shot
  fires one beam, two with the Charge Beam, three with the Wide Beam and above, and what an enemy takes depends on
  how many reach it. The weakest beam doing 1 damage to an armoured enemy is accepted, on purpose.
- **Built the same day.** The weapon scale is 3, chosen by damage per second against Soma's rather than per hit
  (`m5-samus-castle.md` 7: measured, she lands about six hits a second to his two, so at the old 17 she was nine
  times his best; at 3 she is about one and a half times). Her defence is a stat of her own in Aria's own formula:
  base 11, Varia +20 and Gravity +20 -- each a pickup of its own, so either alone gives 31 and both give 51, which
  lands on Fusion's own 60 / 30 reduction without a damage table of ours
  (`m4-samus-life.md` 5.1, check `samus-life` S3, breakage `no-defence`).
- **Her damage follows the engine she is in.** The lead, when this was first left for later: "I don't understand
  why that final gap still exists, shouldn't that be resolved as part of this issue?" Right: on a MARS base her
  pickups moved nothing, because MARS replaces Fusion's per-projectile damage with rules of its own. The unit now
  calls MARS's own three routines inside the swap on a MARS base, and keeps Fusion's table on a vanilla one
  (`m5-samus-castle.md` 8, check `samus-damage-mars-demo`, breakage `table`).
- **Reading:** "the same way the MARS rando functions" is read as being about placement logic, which is a later
  piece; nothing here changes what the randomizer places.

## Her own sprite on the pause page, in the suit she wears (2026-11-13)

The lead, on the hand-made portrait of the previous section:

> Are you not able to simply copy Samus's facing forward sprite? That would look much better than what you've
> invented

and then, while it was being built:

> If it's possible to have the Samus picture correspond with the suit she's wearing, that would be ideal. But if
> not, jus stick with the blue fusion design

What this fixes:

- **Built the same day.** The hand-made drawing is gone. The portrait is her own sprite: the frame Fusion stands
  her in facing the screen (mf `sSamusAnim_OnSavePad_Right` frame 1), read out of the Fusion half whenever the page
  draws it and composed into the panel. Nothing of either game is committed; the unit follows Fusion's own
  animation data at run time, the way the rest of her unit follows Fusion's code (`m4-samus-life.md` 5).
- **The suit is ideal, and it is what happens.** The picture is drawn with her live palette - the one her sprite
  itself is drawn with, which Fusion sets from her suit byte every frame - so it wears the Fusion suit, Varia or
  Gravity as she does, and the suit a seed gave her (on the MARS demo she already has Gravity, and the picture is
  purple there and blue on the vanilla demo). Checked against Fusion's own palette for each of the three suits
  (check `samus-life` B, breakage `no-portrait`).
- **Reading:** "simply copy" is about the picture only; it is not a licence to copy ROM bytes into the repository,
  so the art is read at run time and the check composes it from the lead's own ROM. The rest of the queue stands,
  and damage scaling is next, with the figure put to the lead before it is set.

## A more detailed portrait, and damage scaling next (2026-11-13)

The lead, on the plan to measure her basic beam against Soma's knife at level 1 before proposing a figure, and on
the first portrait:

> That sounds good, are you able to make a more detailed looking Samus menu picture with more colors?

What this fixes:

- **Built the same day.** Her portrait is now 48 x 48 px in fifteen colours of its own, instead of 32 x 32 in three
  tones borrowed from the page. The page's cells name the palette row they are drawn with, and of the sixteen rows
  four are named by no page of the menu and no room, so the drawing takes one of them and the unit writes its own
  colours into it; the page's own panel colour is read from the page so the background still matches
  (`m4-samus-life.md` 5, check `samus-life` B, breakage `no-portrait`).
- **Reading:** "more colors" is about the picture only. The rest of the queue stands in the order of the fifth
  report, and damage scaling is next, with the figure put to the lead before it is set.
- The drawing was kept as characters in `src/samus/life.c`, generated by a spike that drew it without an emulator.
  Superseded the same day by her own sprite (the section above), which replaced both.

## Process (2026-11-10)

- The bootstrap phase runs on Fable 5.2 with Ultracode, orchestrating Opus 5.5 agents. Once the project is established, Ultracode is to be switched off; the lead asked to be reminded.
- The lead's existing Aria of Sorrow project (diamondsoul) may be read for reference. It must not be modified.

## The story cutscenes come out (2026-11-14)

The lead, after the Clock Tower's Graham scene softlocked on one build and then did not play at all on the next:

> Ok so the Graham cutscene didn't occur at all now, which is fine. It might be better to just remove the
> cutscenes if that's easier.

and, asked whether to write it up rather than do it quietly:

> Yes, write it up

What this fixes:

- **The story scenes are not part of this game.** A randomised run has no story order to tell, the scenes hold
  the player still while they play, and each one is a way for a hero the scene was not written for to be left
  without control: the Clock Tower's Graham scene did exactly that on the build of 2026-11-14
  (`m5-samus-castle.md` 11.1). Taking them out removes a whole class of fault rather than one instance of it.
- **Reading:** this is about Aria's *story* scenes -- the ones that take control, run dialogue and hand it back.
  It is not about the opening in 00-00 (already marked as seen by the arrival, `src/aria/crossing.c`), the
  game-over and ending sequences, or anything of Fusion's; those stay until the lead says otherwise.
- **Reading:** "if that's easier" is about the cost of removal against the cost of making each scene work for
  either hero. Where a scene's flag also gates a door or an item, the flag is still set -- the scene is skipped,
  not its consequences.

## 2026-11-14, later: the cutscenes stay, the hero is held, START skips them

After playing the build whose unit deletes each story scene, and seeing the HUD and the music left broken behind
one (`m5-samus-castle.md` 20):

> Just so you know, the Fuse rando simply immobilizes Soma during cutscenes, but uses the New Game+ behavior
> where all cutscenes can be skipped by pressing start. Just a suggestion if it would get rid of these issues

What this fixes:

- **A scene that is deleted never finishes.** Aria's scenes take the HUD down, stop the room's music and change
  the screen's palettes on purpose, and put all of it back themselves when they end. Deleting the entity under a
  running scene leaves every one of those changes in place: measured in Yoko's room, the HUD stays garbled
  (`m5-samus-castle.md` 20.1). Deleting it sooner cannot help, because the damage is done by the scene's own
  creation, before there is an entity in a slot to find (20.2). Letting Aria run the scene and end it is the only
  way the screen comes back without the unit learning to undo each thing a scene does.
- **It answers the original complaint too.** What the directive of earlier today was for was a hero left without
  control for ever while Graham walked to the exit. A scene that holds the hero and ends -- or that the player
  ends with START -- does not do that.
- **Reading:** this replaces the earlier directive of today ("The story cutscenes come out"), it does not sit
  beside it. The scenes play again, for either hero; the unit stops deleting them; the hero is held while one
  runs, as Aria holds its own; and START skips a scene, which is what Aria's own New Game+ already does.
- **Reading:** "the New Game+ behavior" means Aria's own skip, reached by whatever flag Aria tests for a cleared
  file, not a skip of ours. Found and set, not reimplemented.
- **Not yet done.** Nothing of this is built yet; the build of 2026-11-14 evening still deletes scenes.

## 2026-11-15: an official title screen and menu, from the lead's own art

With a picture attached (now `art/title-source.webp`):

> Sounds good. Can we make an official looking title screen and menu UI now? I made this for you

What this fixes:

- **The image powered on to a list of files on black.** It now opens on the lead's picture with PRESS START, and the
  files are drawn over it (`m6-title-screen.md`).
- **Reading:** the picture is the title as drawn, PRESS START included, which blinks; START (or A) goes on to the
  files and B goes back. A soft reset returns to the title, as a power-on does. A death and a Continue never show it,
  and neither does a crossing: the rule that no title screen may appear at a crossing is untouched.
- **Reading:** "menu UI" is the kernel's own screen -- the files, New, Continue, Erase and the hero question --
  restyled over the dimmed picture with the same choices and words. The games' own pause menus are not part of it.
- **Reading:** the picture is the lead's own work, committed as part of the project under its licence
  (`THIRD-PARTY.md`).

## 2026-11-15, later: the title plays one of the two title themes, at even odds

> Let's add sound, are you able to roll a 50% chance for each game's main menu theme to play?

What this fixes:

- **The title was silent.** It now plays Fusion's or Aria's theme, each game's own driver playing its own song
  (`m6-title-screen.md` 6).
- **Confirmed by the lead** ("Title song is right", 2026-11-15): "main menu theme" is the music of each game's title
  screen: Fusion's `MUSIC_TITLE` and Aria's song 27. Aria's file select has a song of its own (14), not used.
- **Reading:** the roll cannot be chance at power-on (the machine starts the same way every time), so it comes from
  what play changes: the save directory's write counter, and after a soft reset the game's frame counters. Over many
  sessions it is even; a blank cartridge always starts with Fusion's.

## 2026-11-15, evening: Samus in the castle -- the six open items, and what poison and curse do to her

Shown the six faults `m3-heroes.md` 5 and `m5-samus-castle.md` still record (the railings, her shot graphics after
a beam pickup, poison and curse, water, the slowdown, the ledge hang), with "energy drain for poison, blocked
missiles for curse" offered:

> 1: Yes
> 2: Yes
> 3: Yes. Both suggestions are good
> 4: Yes
> 5: Yes, I was still getting decent slowdown at max fire rate of the full beam while running
> 6: yes. there were also some odd ledges that she would momentarily grab but then always instantly let go.

What this fixes:

- **All six are to be repaired**, in that order.
- **Poison drains her energy; curse blocks her missiles.** Aria's ailments already stand on her (`m5-samus-castle.md`
  37); these are what they now do to her, in place of what they do to Soma.
- **Reading:** the drain runs on Aria's own 600-frame poison clock and takes one energy every 15 frames of it, never
  her last (a design value: Aria's poison quarters Soma's stats and drains nothing, so there is no figure of its
  own to copy); "blocks missiles" is her missile button refused for as long as Aria's curse lasts, which also
  refuses the missile charge and, in the ball, power bombs (to be confirmed).
- **Not changed: the water's speeds.** Item 4 as offered included Fusion's underwater slowing; the lead had
  decided "Leave land speeds" on 2026-11-13, and the offer called it a fault by mistake. It stays off until the
  lead says otherwise (asked, `m5-samus-castle.md` 42.4).
- **New fault**: ledges she grabs for a moment and always lets go of at once; found by the lead, place not given.
- **The slowdown** to look at is the full beam at its highest rate of fire while running.

## 2026-11-15, night: the railings as for Soma, Fusion's underwater physics, curse and power bombs

Asked three things after the evening's batch (whether her shots and bombs should be drawn in front of Aria's railings
although Aria draws Soma's own weapon behind them; whether "Leave land speeds" still holds for water or Fusion's
underwater slowing should go on; whether curse should also block power bombs), the lead answered:

> 1. Same as Soma
> 2. Fusion's underwater physics
> 3. Yes

What this fixes:

- **The railings: as Aria does for Soma.** Her shots, bombs and ball keep the priority Aria gives its own hero's
  weapon, which is his body's: behind the railing layers where his knife is behind them (`m5-samus-castle.md` 45).
  Nothing to change; the item is closed.
- **Water: Fusion's underwater physics.** This replaces "Leave land speeds" (2026-11-13). In Aria's water Fusion's
  own routine slows her as it does in Fusion's water: without the Gravity Suit (or SA-X's) two thirds of the gravity,
  three eighths of the fall cap, half the horizontal accelerations and caps, the Speed Booster's charge lost, and the
  rest of Fusion's own underwater rules (`m5-samus-water.md` 5). With the Gravity Suit nothing slows her, as in
  Fusion.
- **Reading:** "Fusion's underwater physics" is Fusion's movement in water, not its water graphics: the float of
  2026-11-12 stays (she rests on a line under the surface without the suit and sinks with it), and her splash stays
  Aria's (the evening's item 4); Fusion's own splash and breathing bubbles are not drawn in the castle.
- **Confirmed: curse blocks power bombs too.** The evening's Reading stands: while Aria's curse lasts her missile
  button is refused, which also refuses the missile charge and, in the ball, power bombs (`m5-samus-castle.md` 42.2).

## 2026-11-15, night: the slowdown pass

After Fusion's underwater physics went in, the lead said of the slowdown measured in `m5-samus-castle.md` 43 (running
and firing her full beam at its fastest among enemies):

> Go ahead with the slowdown pass

What this fixes: a pass of its own on the castle's speed while she runs and fires, measured against Soma in the same
rooms, with no change to what the game does (every cut is checked against Aria's or the old behaviour);
`m5-samus-speed.md` section 10 is its record.

## 2026-11-15, night: a playtest mode for Samus in the castle

Told what was left before Samus in the castle could be packaged for a full playtest (her owned upgrades lost after a
death, a Continue or a cold boot; a coloured block at every room change; the slowdown among many enemies; two reports
not reproduced; what was never tried; which image and start), the lead answered:

> fix just that first issue, ignore the colored block issue.
>
> My thinking for this mode has Samus start at the beginning of the Space Station, descending from her ship. I'd like
> for Samus to be able to board her ship (if possible, run the animation where the ship leaves the station), then have
> Samus appear at the start of the Castle, outside with Mina and Arikado.
>
> In addition, I'd like all of the Aria pickups to be replaced with Fusion pickups, with upgrades distributed roughly
> according to the logical progression of vanilla Aria

and, a moment later:

> The final produce will have all the pickups between Aria and Fusion randomized, but the above is what I want for
> this test of Samus in the castle

What this fixes:

- **Now:** her owned upgrades (MARS's record of what she owns) survive a death, a Continue and a cold boot.
- **Not now:** the coloured block at room changes (`m5-samus-castle.md` 12.4) is left alone.
- **A playtest mode for Samus in the castle:** she starts at the beginning of the station, coming down from her ship;
  she can board the ship again (with Fusion's own animation of the ship leaving, if it can be run); she then arrives
  at the castle's start, outside, with Mina and Arikado.
- **In that mode** every pickup of Aria's is a Fusion pickup, her upgrades placed roughly along vanilla Aria's own
  progression. A fixed placement for this test, not a randomization: the final product shuffles the pickups of both
  games together (the randomizer, later).

**The lead's answers the same night** (asked four questions):

> Ship-leaving shots only
>
> Potions, Equipment, food, money bags, soul canisters, books
>
> You approve a table
>
> Would it be possible to add an option to return to the station via a dialogue interaction with Arikado or Mina?

What this fixes:

- **The departure:** after she boards, Fusion's own shots of the ship leaving the station play (from its ending
  cutscene), cut before the station falls into SR388; then the castle's start.
- **What becomes a Fusion pickup:** the castle's potions, equipment, food, money bags, soul canisters and books.
- **The placement** of her upgrades is a table the lead approves before it is built in.
- **The way back:** a conversation with Mina or Arikado in the castle offers a return to the station (to be
  built; asked as "would it be possible": it is, with Aria's own text box and choice).
- **Reading (to be confirmed):** what the list leaves out stays Aria's: the HP, MP and Heart max-ups, the Magic Seals
  (the keys of Aria's boss doors), and every soul or item an enemy, a boss or a candle drops.

**Approved the same night**, with one more item:

> Approve, build it. Also I just realized ice beam, ice missiles, and diffusion missiles don't freeze enemies and
> make them standable like Fusion does. Add that to the implementation list. Fan out a bit if needed

What this fixes:

- **The placement table of `m7-samus-mode.md` is approved** as it stands, and the mode is to be built.
- **Freezing, as Fusion does it:** her Ice Beam, Ice Missiles and Diffusion Missiles freeze Aria's enemies, and a
  frozen enemy is something she can stand on. Added to the mode's list (it applies to her in the castle generally).
- **Fan-out allowed** for this work ("a bit, if needed"): the freezing and the pickups go to side sessions of their
  own, each in its own worktree, with the RAM and palette they may take assigned in advance (`m7-samus-mode.md` 6);
  the journey (start, boarding, departure, arrival, the way back) stays in the session that started them.


## 2026-11-16: the sixth play report, the Samus playtest mode played up to Graham

After a full playthrough of the playtest mode up to Graham, the lead wrote, in two messages:

> * The cutscene video shows the station crashing when I prefered the beginning when the ship pulls out
> * Sometimes the major pickup jingle gets cut off early

> * The pushable box puzzle in study is intangible
> * The backdash puzzle in study is impossible with Samus
> * Big Golem has broken hit boxes, he doesn't shield and is really hard to hit
> * Samus is too big in ball form to dodge Death or Balore. Can we shrink the hittable size of Samus's hurtbox to the
>   same as Soma's
> * Beams need to be like twice as strong
> * Missiles need to be like half as strong
> * The waterfall leading to Forbidden should be inaccessible without gravity suit
> * The chests containing treasure and rippers are intangible
> * The room right before Legion has a floor issue where Samus clips into it
> * Legion doesn't spawn and results in a softlock
> * The Arena elevator is intangible, results in a softlock without flight
> * The bottom challenge room of arena doesn't function
> * Can't save after using warp - suspend fixes it
> * Weird sound in background while using space jump
> * No Giant bat soul - no True ending in Graham fight
> * The wrecking balls that break walls are intangible, like in Top Floor and Arena.
> * Graham is still intangible and can't be beaten

What this fixes:

- **Decided by the lead (numbers):** in the castle her beams do about **twice** their present damage and her missiles
  about **half**.
- **Decided by the lead (world rule):** the waterfall that leads to the Forbidden Area cannot be passed by Samus
  without the Gravity Suit.
- **The departure** shows the ship pulling out of the station, not the station falling. The directive of 2026-11-15
  ("cut before the station falls into SR388") is not met by the image played.
- **Her hurtbox:** what Aria's enemies can hit is no larger than Soma's. **Reading (to be confirmed):** this holds in
  every pose, and in ball form her box is no larger than Soma's crouching box.
- **The queue of repairs**, in the lead's words above, one at a time: the pickup jingle cut short; the Study's
  pushable box; Big Golem's hit boxes and missing shield; the chests; the floor before Legion; Legion not spawning;
  the Arena's elevator; the Arena's bottom challenge room; saving after a warp; the sound under the Space Jump; the
  wall-breaking wrecking balls (Top Floor, Arena); Graham.
- **Questions for the lead, not repairs:** the Study's backdash puzzle needs a way through for her own moves, and the
  true ending needs a condition she can meet. VERIFIED (`docs/research/08-content-and-mechanics.md`, ending rules):
  the true ending asks for Flame Demon, Giant Bat and Succubus equipped against Graham; in this mode Giant Bat's
  canister holds her Screw Attack (`m7-samus-mode.md` 3), and she equips no souls in any case.

**The lead's answer on the true ending, the same day:**

> 3 souls, same as in Aria. Unrandomized, they should be Flame Demon, Giant Bat, Succubus. I was able to get Flame
> Demon and Succubus, but the Giant Bat canister was replaced by Screw Attack

What this fixes:

- **Her true ending asks for the same three souls as Soma's:** Flame Demon, Giant Bat and Succubus (unrandomized).
  She could already collect Flame Demon and Succubus in the playtest; Giant Bat's canister (08-00) holds her Screw
  Attack (`m7-samus-mode.md` 3), so she cannot have it.
- **Confirmed by the lead** ("Yes, both", asked whether the 08-00 canister should give her both): the Giant Bat
  soul comes to her with the Screw Attack from the same canister, so the placement table is otherwise unchanged.
- **Reading (to be confirmed):** since she equips no souls, *owning* the three is what counts for her against
  Graham.

**The lead's answers to the Samus castle session's questions, the same day:**

> 1: Samus can equip souls in the pause menu, they just don't do anything. Can we make it so she has to equip them
> for true ending? Same as Soma?
>
> 2: Correct
>
> 3: Simply open the puzzle for her
>
> 4.) The Chronomage rewinds in the hallway leading to the Dainslef in quarters

What this fixes:

- **Her true ending is Soma's rule:** Flame Demon, Giant Bat and Succubus **equipped** (in the pause menu, where she
  can already equip souls that do nothing for her) when Graham is fought. This replaces the Reading above that owning
  them would count.
- **Her hurtbox:** the Reading above is confirmed: in every pose her box is no larger than Soma's, and in ball form no
  larger than his crouching box.
- **The Study's backdash puzzle is simply open for her.**
- **The time-stop gate:** Chronomage rewinds in the Inner Quarters hallway that leads to the Dainslef's room (04-00,
  where her Ice Missiles are in the playtest mode). That is where her Galamoth equivalent is to be measured.

**The lead's answers to the open items of the sixth report (`m7-sixth-report.md` 9), the same day:**

> * Yes
> * build it
> * In the bottom of Forbidden Area. There's a long hallway with treasure chests, then in the next room there's a
>   chest containing a bunch of Rippers
> * Fix hitboxes should be enough
> * Fix them
> * It's just sorta a constant highish pitched scratch behind the normal space jump sound
> * disregard

What this fixes (the bullets answer the open items in the order they were reported):

- **Reading:** "Yes" answers the Chronomage item: build her Galamoth equivalent in 04-02 (his rewind applies to her,
  and freezing him stops it, the lead's own idea of the same day).
- **The wrecking balls:** build their answer to her fire.
- **The chests:** in the bottom of the Forbidden Area, a long hallway of treasure chests, then a room with a chest
  holding Rippers.
- **Graham and the true ending:** the hitbox repair is taken as enough; nothing more to build for them.
- **Legion, the floor before it, the Arena's bottom challenge room and saving after a warp:** fix them.
- **The Space Jump:** a constant, fairly high-pitched scratch under the normal Space Jump sound.
- **The jingle cut short:** disregarded.

**The lead's playtest notes on the first fixes of the sixth report (image of 2026-11-16, 03:17), the same day:**

> * New damage numbers look good for now, might tweak in future
> * Looks great
> * Perfect
> * Excellent
> * Fixed
> * Fixed
> * Not quite. The elevator floor is tangible now, but there are still gaps on the left and right sides that Samus can
>   fall through. In addition, her up or down input doesn't cause the elevator to move like it should.
> * Hurtbox is good now
> * Giant Bat did not spawn from the canister after Balore in addition to Screw Attack

What this fixes (the notes follow the fixed items in the order reported, `m7-sixth-report.md` 1-8):

- **Accepted by the lead:** the damage figures (for now), the departure, the waterfall, the objects and boss parts,
  the Study's puzzle and crate, her hurtbox.
- **The Arena's elevator is not yet right:** she can fall through gaps at its left and right sides, and her UP or DOWN
  does not move it.
- **The 08-00 canister** (after Balore) gave her the Screw Attack but not the Giant Bat soul, which it was confirmed to
  give as well (`e870ae6`); that was never built.

**The lead's testing notes on the second round of the sixth report, the same day:**

> * Elevator: Good
> * Giant bat: Good
> * Chronomage: Good. You can use ice to freeze chronomage and get through, or screw attack to kill it if you're fast
>   enough. I like that
> * Wrecking balls are good
> * Chests are good
> * Legion floor dip is good, but the boss still refuses to spawn.
> * Arena challenge room is good, but there are some spikes on the ceilling that don't seem to have a hitbox.

What this fixes:

- **Accepted by the lead:** the elevator, the Giant Bat soul, Chronomage (freezing him, or killing him with the Screw
  Attack when fast enough: the lead likes both ways), the wrecking balls, the chests, the floor before Legion, the
  Arena's challenge room.
- **Still open:** Legion does not spawn for her; the challenge room's ceiling spikes do not hurt her.

**The lead's notes on freezing, the same day:**

> Very impressive implementation first of all. Frozen enemies can be a bit jank even in native Fusion, so already
> you've done well. Some oddities:
>
> * Poison worm (and I assume giant worm) still move while frozen
> * Frozen Triton still has a hitbox on his trident
> * Ice doesn't seem to freeze fish head, didn't test on bone pillar
>
> It might be worth doing a frozen enemy audit on all enemies, there's bound to be some more weirdness

What this fixes:

- **To repair:** Poison Worm (and, the lead assumes, Giant Worm) moves while frozen; a frozen Triton's trident still
  hurts; Fish Head does not freeze (Bone Pillar untested).
- **To do:** an audit of freezing across all of the castle's enemies.

**The lead's answer on the two listening trials for the Space Jump scratch (no buzz, no reverb), the same day:**

> neither

What this fixes:

- Neither the Screw Attack's buzz nor Aria's reverb is the scratch. The scratch was found by measuring against the
  native game and fixed in `m7-sixth-report.md` 20 (her Space Jump's noise note).

**The lead, after playing the fix (`m7-sixth-report.md` 20), the same day:**

> Scratch is gone

What this fixes:

- **Accepted by the lead:** her Space Jump's sound (the noise note at Fusion's pitch, her PSG notes at a quarter, her
  landing ending the spin's sound).

## 2026-11-16: what remains for Samus (after the sixth report's repairs)

> We're getting close now: Remaining issues:
>
> * Frozen flame demon wings move with screen
> * Graham still only takes one hit before becoming undamageable
> * Legion corpse spawns hurt Samus but can't be damaged

What this fixes:

- **To repair:** a frozen Flame Demon's wings move with the screen; Graham takes one hit of hers and then no more
  (reported before as "hurtable right when his fight started, but then not after"); the corpses Legion sheds hurt
  her but cannot be damaged by her.

**The lead, asked whether her damage against Graham's defence of 100 should be raised (beam 1, missile 10, charged
beam 24 a hit by Aria's own rule; `m7-sixth-report.md` 21), the same day:**

> Keep Aria's rule

What this fixes:

- Her damage against Graham (and any enemy of high defence) stays Aria's own step: her attack against the enemy's
  defence, as for Soma. No boss-specific scaling.

## 2026-11-16: small tweaks after the repairs of section 21

> Ok excellent, just a couple small tweaks:
>
> * It seems that a item pickup jingles are interuptted if another sound occurs during it
> * Sideways moving platforms in Reservoir don't move Samus when she stands on them
> * Vertical Gears in clock tower can be dropped down through - shouldn't be able to
> * Julius's Grand Cross doesn't pull Samus
> * Game crashes after beating Chaos. no big deal as this is a reset anyway
> * Missiles and Beams are too weak. Can we scale it so a fully upgraded beam does 20 damage to Chaos core with all
>   eyes down? And a fully upgraded missile does 50

What this fixes:

- **To repair:** her item jingle is cut off by another sound; the Reservoir's sideways platforms do not carry her;
  she can drop through the Clock Tower's vertical gears; Julius's Grand Cross does not pull her.
- **Low priority** (the lead: "no big deal as this is a reset anyway"): the game crashes after Chaos is beaten.
- **Her damage, a new scale:** a fully upgraded beam does 20 to Chaos's core with all its eyes down, a fully
  upgraded missile 50. **Reading:** the scale factors of section 1 (beams x 6, missiles x 3/2) are set so that Aria's
  own damage step lands on those figures against the core's defence, and stay Aria's rule against everything else
  (the lead's "Keep Aria's rule" of the same day).

## 2026-11-16: notes from a full playthrough of the playtest mode

> Notes from full playthrough:
>
> * Music doesn't loop on title screen
> * Pseudo-screw attack doesn't work - spin jumping into an enemy with a full charge should do damage to that enemy.
>   If the damage is enough to kill, Samus isn't damaged. If it's not enough, it's a trade
> * When walking into the tall room in Eastern Reservoir with the boat pushing puzzle, there's a weird clipdata in the
>   doorway that partially blocks Samus
> * That same boat in the above room can't be pushed.
> * Red minotaur (and I assume regular ones too) axes aren't frozen when frozen with ice
> * Can we pause the shinespark timer when warping and saving?
> * Julius doesn't recognize when Samus is morphed or crouched. When Soma crouches, Julius does a crouching whip
>   attack to counter.

What this fixes:

- **To repair:** the title screen's music does not loop; her pseudo Screw Attack (a spin jump with a full charge)
  does no damage (Fusion's rule: it hurts the enemy, she is unhurt if it kills, a trade if not); a doorway of the
  Eastern Reservoir's tall boat room partly blocks her; that room's boat cannot be pushed by her; a frozen Minotaur's
  axe is not frozen; Julius does not see her crouched or in the ball (he answers Soma's crouch with a crouching whip).
- **Asked for:** the shinespark timer paused while she warps and while she saves.


**The lead, the same day, after the playthrough notes:**

> One more thing. Weapon scaling felt good at endgame but a bit too strong at early game still. Is it possible to
> change the scaling so the starting beam does 10dmg to a Merman, but the full beam remains what it currently is?
> Make the base beam weaker but give the upgrades more weight.

What this fixes:

- **Her beam's scale, again:** the starting beam does 10 to a Merman (enemy 3, defence 3); a fully upgraded beam
  stays as it is (20 to Chaos's core with all eyes down). **Reading:** the scale grows with her beam upgrades, not
  in one step: MARS's plain shot is worth 2 + wave + ice + wide, and its attack becomes (86 x that - 136) / 3, 12 at
  the start and 98 at the end (40 and 69 between); her charged shots, flares and pseudo Screw Attack take the same
  factor of their own figures. Missiles, bombs and contact are unchanged (`m7-sixth-report.md` 23).

## 2026-11-17: the Samus mode is done for now; next, the Soma mode (Soma in the station)

> Ok, let's consider Samus mode good for now and move on to Soma mode - Soma in the station. When selecting Soma,
> he'll spawn in the first room outside the castle with Mina. The same dialogue option will take him to the Station.
> What do you have on the to-do list to get Soma fully playable on the station?

What this fixes:

- **The Samus playtest mode is closed for now** (`m7-samus-mode.md`, `m7-sixth-report.md`); its open items (the
  Reservoir's sideways platforms, the crash after Chaos) wait.
- **Next: a Soma mode**, the mirror of the Samus mode. New as SOMA starts in the first room outside the castle,
  where Mina is; her conversation's "Return to the station?" choice (the Samus mode's) takes him to the station.
  **Reading:** "the first room outside the castle with Mina" is the room the Samus mode's castle start uses, where
  she arrives from her ship; "fully playable on the station" means the station played through as Soma, as the
  castle is played through as Samus.

**The lead's answers on the Soma mode, the same day** (asked: one image or two; what the station's item spots give
him; how he passes the station's gates; then "What are your thoughts on these ideas?"):

> 1: One image is fine, this is just for testing. The final product will be a combined randomizer
> 2: The station's item spots will give weapons, armor, accessories, ability soul canisters, healing items, etc.
> Roughly arranged for vanilla power creep and enough movement to allow progression
> 3:
>
> Screw Attack blocks: Giant Ghost Soul
> Bomb blocks: Bat Soul
> Speed Booster blocks: Black Panther Soul
> Power Bomb blocks: Mandragora Soul
> Missile blocks: Slime Soul
> Ladders: Allow Soma to climb
> Water: Skula and Undine
> Lava, acid or heat, or cold: Galamoth

What this fixes:

- **One playtest image** holds both modes: New as SAMUS is the Samus mode, New as SOMA the Soma mode. It is for
  testing; the product is the combined randomizer.
- **The station's item spots give Soma Aria's things:** weapons, armour, accessories, soul canisters, healing items
  and the like, placed roughly in vanilla's order of power and with movement enough to progress (a placement table,
  as `m7-samus-mode.md` 3 was for her).
- **The station's gates, for Soma:** Screw Attack blocks by the Giant Ghost soul (blue); bomb blocks by the Bat soul
  (red); Speed Booster blocks by the Black Panther soul (blue); Power Bomb blocks by the Mandragora soul (red);
  missile blocks by the Slime soul (red); ladders climbed by Soma; water by Skula and Undine (yellow); lava, acid,
  heat and cold by Galamoth (an ability soul, Aria's bit 5). Soul categories VERIFIED from diamondsoul's enum table
  (`docs/re/qol-blobs/enums.json`, RED, BLUE, YELLOW); Galamoth is in none of them.
- Still open: whether every soul must work on the station or only those placed there; experience and soul drops
  from station enemies; how far "fully playable" goes (bosses, SA-X, the ending).

**The lead, the same day, on the hazards:**

> Galamoth alone: Immune to hot rooms, cold rooms, partial damage reduction from lava and acid
> Galamoth plus Skula: Immune to hot rooms, cold rooms, and lava. Large damage reduction from acid.

What this fixes:

- **Galamoth alone** protects Soma on the station from heat and cold entirely, and from lava and acid in part.
- **Galamoth with Skula** protects him from heat, cold and lava entirely, and from acid largely.
- **Confirmed by the lead ("Yes, Fusion's rates"):** this is Fusion's own suit rule with Galamoth as the Varia Suit and Galamoth with
  Skula as the Gravity Suit, so the figures are Fusion's (mf `SamusHazardDamage`, read): with no protection acid
  hurts every frame, lava every 3rd frame, cold every 4th (with a knockback about every 1.5 s); with Galamoth heat
  and cold nothing, lava every 5th frame, acid every 2nd; with both, lava nothing, acid every 4th frame. What one
  hurting frame costs him stays his own figure (`m4-soma-life.md` 5).

**The lead, the same day, on the plan (`m8-soma-mode.md`):**

> HP Max Up and MP Max Ups aren't items in Aria. HP and MP max is increased via leveling. Add experience to killing
> station enemies. Those smaller spots can either be healing items to match energy tanks, or other soul canisters
>
> I'm a bit concerned about morph holes off the ground, I don't see how Soma will be able to get in them. Discuss
> ideas to solve.
>
> Let's have Soma sink and move slowly by default (match Aria skula movement), and then after he equips skula on the
> castle, then he can move in the water unaffected like gravity suit. Sound good?
>
> Free back dash, no free slide.
>
> Bat is not a forward flying weapon, it makes a circle around Soma. I'm not sure if it can hit bomb blocks under him
> though

What this fixes:

- **No max-up items** (the plan's 3.2 was wrong: Aria raises maximum HP and MP only by levels). **Station enemies give
  him experience**, and his levels raise his maxima and stats as Aria's do.
- **The small spots:** healing items where the Energy Tanks were, or other soul canisters.
- **Water on the station:** by default he sinks and moves slowly, as Aria moves him under water with Skula; with
  Skula equipped water does not affect him, as the Gravity Suit frees Samus. **Reading:** "equips skula on the
  castle" is read as having Skula equipped, wherever (the menu is where souls are equipped); the castle's own water
  stays Aria's.
- **The back-dash is free on the station; the slide is not** (it comes with Skeleton Blaze).
- **The Bat soul circles him.** Measured the same day (`m8-soma-mode.md` 4): its ring never reaches below his feet.
- **To discuss:** how he gets into one-block holes that start above the floor.

**The lead, the same day, after the Bat measurement:**

> Looks like Bat won't work, how about Buer instead?

What this fixes: **Buer's soul (blue) opens bomb blocks on the station**, not the Bat's. Measured the same day
(`m8-soma-mode.md` 4): Buer's two fire wheels circle him with their middles from 48 px above his feet to 8 px below
them and 28 px to either side, so they reach a bomb block he stands on.

**The lead, the same day, on the revised plan's nine decisions (`m8-soma-mode.md` 9):**

> Approve as proposed

What this fixes: the Soma mode is built to `m8-soma-mode.md` as revised:
1. the ability spots' table of 3.1 (Slime, Skeleton Blaze, a weapon, Buer, Malphas, Black Panther, Flying Armor,
   Galamoth, Undine, a weapon, Mandragora, Hippogryph, a weapon, Skula, a soul or armour, Giant Bat, Giant Ghost);
2. the minor spots: healing items at the 20 Energy Tank spots, then the castle's gear, its remaining consumables and
   about 22 other soul canisters, dealt in vanilla order by when he first reaches each spot (the souls themselves are
   still to be named: the generator's table is shown to the lead before it is built);
3. the raised one-block holes: a mid-air slide with Skeleton Blaze, and room edits for any it cannot reach, once
   they are counted;
4. Giant Ghost: his body breaks Screw Attack blocks while the ghost is out;
5. Mandragora breaks bomb blocks as well as Power Bomb blocks, as a power bomb does;
6. ladders: a borrowed pose of his;
7. the question on his first trip: "Go to the station?";
8. experience from each Fusion enemy's health, scaled to vanilla Aria's curve, tuned after a first play;
9. the scope: every area reachable and every item boss beaten first; the SA-X, the Box fights and the ending later.
The first slice for the lead to play: the journey, his moves, his menu, the pickups, experience, and the Main Deck
and Sectors 1 and 2 as far as Zazabi.

**The lead, the same day, on the extra soul canisters:**

> In regard to the 22 extra souls. We need to get every soul working on the station, it it doesn't matter which 22
> they are, they may as well either be random or multiple so Soma ends up with all of them

What this fixes:

- **Every soul must work on the station** (the lead's word of 2026-11-13 again), not only those the first plan placed.
- **The extra canisters give him every soul he does not otherwise get.** **Reading:** "multiple" is taken: each extra
  canister holds several souls, so that with all of them he owns every soul once. The souls are dealt in vanilla
  Aria's order (the castle area where each soul's enemy is first met), early souls in early canisters, so the power
  curve holds; random is the randomizer's, later. The Sector 4 data room's spot (3.1's "another soul or armour") is
  one more such canister.

**The lead, the same day, while the Soma mode's second piece was being checked:**

> Continue working down your list without my input until you hit 90% usage

What this fixes: the Soma mode's pieces (`m8-soma-mode.md` 8, the first slice's order) are taken one after another
without asking, each built, checked, documented and committed, until the account's usage reaches 90 %.

**The lead, the same day, while the gate souls were being built:**

> You may surpass the 90% limit, finish this session of work

What this fixes: the stop at 90 % usage is lifted for this session: the piece in progress (Giant Ghost) is finished,
checked, documented and committed past it. **Reading:** "this session of work" is the session that received it; the
next session starts from the hand-over (`m8-soma-mode.md` 20 to 26 and the list there).

## 2026-11-17, evening: the placement table approved with two moves; Opus 5.5 orchestrated on what remains

> Use the final 3% to orchestrate Opus 5.5 to get working on the remaining items. One note about the placement
> table. Place Double Jump in the Quarantine Bay, and place Giant Bat at Zazabi. Soma's jump is a lot shorter than
> Samus, so we'll need these to get by. Add that change and the placement table is approved, get to work. Once we run
> out of Fable usage, resume with Opus 5.5 on the orchestrated plan. Disregard the 90% overall usage limit

What this fixes:

- **The placement table (`m8-soma-mode.md` 18) is approved** with two moves: Malphas (the double jump) at the
  Quarantine Bay's item spot, and the Giant Bat at Zazabi's spot, where Malphas was. Soma's jump is much shorter than
  Samus's, so he needs both early. The pickups may now be built.
- **Reading:** the Quarantine Bay's spot is the Main Deck's hidden Missile Tank spot in room 7 (to be confirmed against
  mf's room names by the pickups lane); what that spot held in the first table goes to the Wave Core-X's spot, which
  the Giant Bat leaves, so that nothing is dropped and no other row moves.
- **Orchestration is asked for** (the rule of `CLAUDE.md`): Opus 5.5 agents work the remaining items in lanes, by
  `m8-orchestration.md`; when the Fable allowance is used up, the session goes on with Opus 5.5 on that plan.
- **The 90 % usage stop is lifted** for this work.

**Correction to the Reading above (round 1, the pickups lane; VERIFIED there against mf's room names,
`m8-soma-pickups.md` 11):** the Quarantine Bay is Main Deck room 71, not room 7. The seed places Malphas at room 71's
Missile Tank spot, and what that spot held goes to the Wave Core-X's spot. At a new game that room's clipdata has no
tank at the spot, so the double jump cannot yet be taken on his first visit. **Reading:** the lead's intent is the
double jump on his first visit to the Quarantine Bay; round 2 finds out when the tank appears and makes it takeable
then by a data-only change if there is one (room edits are approved where necessary), reporting what was edited.

**The lead, the same night, asked whether a data-only room edit may put the double jump in the Quarantine Bay at the
start:**

> Yes, edit it

What this fixes: the Reading above is confirmed. Room 71 is edited, data only and for the Soma mode's image, so that
Malphas (the double jump) can be taken on his first visit to the Quarantine Bay; what was edited is reported
(`m8-soma-pickups.md`).


## 2026-11-17: a randomized Samus-in-the-castle seed, with Fuse's logic

> Can you make a randomized seed of Samus in the castle that's logically beatable? Lean usage

> copying Fuse's requirements is allowed if you can assign equivalents to the samus powers

What this fixes:

- **A randomized seed of the Samus playtest mode** (her upgrades and tanks shuffled over the castle's room pickups),
  logically beatable.
- **Fuse's item requirements may be copied** into this project (an exception to "reference only, copy nothing" for
  fusecv's logic), on condition that every Aria ability token in them is given a Samus equivalent. Recorded in
  `THIRD-PARTY.md`; nothing else of Fuse is copied.

## 2026-11-18: a ledge grab for Soma

> No, the issue isn't slide, it's that Samus can grab ledges to traverse higher, and Soma can't. Can you add a ledge
> grab function for Soma so he can get through the room prior to Arachnus (from above)

What this fixes:

- **Soma grabs ledges on the station as Samus does** (Fusion's hanging on a ledge and pulling up), so he climbs where
  she climbs by ledges. Not a slide or placement problem: the table stays as approved (Skeleton Blaze stays at
  Arachnus).
- **The proof is the way into Arachnus's room from above** (the walk's blocker 1, `m8-soma-pickups.md` 13.3: the room
  before the arena, entered from above), walked with real keys.
- **Reading:** his pose while hanging is a borrowed one of his, as for the ladders (decision 6); the pull-up follows
  Samus's own path, as the ladder's pull-up does (`m8-soma-mode.md` 41).


## 2026-11-18: Samus in the castle, small bugs and two rules

> I have some small bugs in the Samus side of things to report:
>
> * Psuedo screw attack is wayyy too strong. It should be equal in strength to the damage of one charged beam shot
>   (whatever beam Samus currently has)
> * Samus spawns in to the Chaos Phase 2 too low into the floor
> * Dryad was able to hit me with seeds and stun me and then hit me with more seeds while I was stunned, effectively
>   stunlocking me. Should probably be invulnerable to seeds while actively being hit by them
> * Samus bonks on the ledge at the start of the hallway leading to the waterfall, she should be able to store a
>   shinespark here.
>
> Two bigger notes:
>
> * The statues in Chaos Phase 1 need a function for Samus. For Soma they lock up his souls. For Samus let's lock her
>   abilities.

> Red statue: Samus can't charge her beam
> Blue statue: Samus can't use Screw Attack or Space Jump
> Yellow Statue: Samus can't use missiles
>
> Also, change the waterfall so the requirement is two-pronged: Must have gravity suit, and must be speed-boosting or
> shinesparking to get through. In kind with that change, make it so Samus has the undine effect while she's running
> in a speed boost, so she can run along the surface of the water, but only while in a speed boost

What this fixes:

- **To repair:** her pseudo Screw Attack hits as hard as one charged shot of the beam she has (not more); her arrival
  in Chaos's second phase stands her in the floor; a Dryad's seeds hit her again while she is stunned by them (she is
  to take no seed while their hit holds her); she bonks on the ledge at the start of the hallway to the waterfall,
  where a shinespark should be storable.
- **Chaos's first phase, its statues lock her abilities** as they lock Soma's souls: the red statue her charge, the
  blue her Screw Attack and Space Jump, the yellow her missiles.
- **The waterfall asks two things:** the Gravity Suit, and a Speed Booster run or a shinespark through it.
- **She runs on water while she boosts**, as Undine lets Soma walk on it; only while the boost lasts.
- The second "bigger note" did not come through; to ask.

## 2026-11-18: notes from playing the Soma mode

> * Backdash doesn't cancel a weapon animation like it should. Make sure to check the vanilla Aria behavior for this
>   one, it's very important.
> * Are you able to have soul drops resemble breakable canisters as in Aria? with the soul flying out and then flying
>   into Soma?
> * Slime persists in the same place after a door transition
> * Slime only seems to deal damage once, it should be able to hit again on a ricochet
> * The red soul strength balancing is way too low. Make winged skeleton the strength of a single regular missile and
>   scale the other red soul strength from there.
> * Gravekeeper was in the first bundle of souls when we're already starting with backdash
> * Are we able to have item sprites for the pickups?
> * Enemies don't seem to drop green X, they should sometimes
> * The red X that came out of the eye door Gadora was grey
> * Soma doesn't have his "holding up" pose

What this fixes (each to be measured against vanilla Aria or Fusion before it is built):

- **The back-dash cancels a swing as in Aria** (the lead: "very important"): Aria's own rule measured first (which
  swings, from which frame, what remains of the swing), then the station made the same.
- **The Slime goes at a door** as every thrown soul should, and **hits again after a ricochet**, by Aria's own rule for
  how often it may hit the same enemy.
- **Red souls' strength:** the Winged Skeleton's spear deals what one of Samus's ordinary missiles deals to the same
  enemy; every other red soul scales from it by Aria's own multipliers (its soul table's +0xA against the Winged
  Skeleton's). A figure for the lead to try.
- **Grave Keeper out of the first canister.** **Reading:** the back-dash is given in this mode, so its soul is no use
  early; it moves to the last canister and the first canister takes the next soul in the order, no other row moving.
- **Pickups look like Aria's:** the station's item spots show Aria's own item sprite while Soma is the hero; a soul
  canister is broken as Aria's are, the soul flying out and then into him. **Reading:** "soul drops" are the
  canisters he takes on the station (Aria's soul-get effect played for each soul in it).
- **X parasites for Soma:** enemies sometimes drop green X (Fusion chooses an X's kind from Samus's needs: with Soma
  the choice reads his MP as her missiles); the red X from a Gadora (the eye door) shows its own red colours.
- **His holding-up pose:** UP held shows Aria's own pose for it on the station.

**The lead, the same day, on the three Readings above:**

> Grave keeper won't be a pickup, soma will start with it by default
>
> Correct
>
> Exactly

What this fixes:

- **Grave Keeper is not a pickup:** a new Soma in the mode owns it from the start (ability soul 0, the back-dash, owned
  and switched on in his record, so his page shows it). It leaves the canisters; the first canister takes the next soul
  in the order, no other row moving. This replaces the Reading that moved it to the last canister.
- **"Soul drops" are the canisters he takes on the station** (confirmed): Aria's break and soul-get effect for each.
- **Green X** (confirmed): the X's kind reads his MP as Samus's missiles, by the refill rule's shares.

## 2026-11-18: mind the usage; cheaper models where quality does not suffer

> Mind your usage, if it helps to delegate simpler tasks to Sonnet 5.5, or even simple lookups to Haiku 5.5, do so.
> Ensure it doesn't degrade the quality of the final product

What this fixes: orchestrated work chooses the model by the task: Opus 5.5 where judgement or measurement decides the
result, Sonnet 5.5 for simpler, well-bounded work, Haiku 5.5 for lookups; the product's quality is the limit. The
rule of thumb is written in `m8-orchestration.md` 11. Round 3, already running on Opus 5.5, is left as it is.


## 2026-11-18: the bonk ledge's place; the workspace's size

> The ledge is in 07-20, coming back from the waterfall. It blocked a shinespark started horizontally in the warp
> room heading to the right through the doorway.
>
> Can you clean up your workspace a bit? There's over 300GB of files there for a 32MB romhack

Asked whether her spark should then still follow the rule of 2026-11-12 ("match shinespark behavior to the
station": Fusion's own, a sideways spark ends where it meets a slope, into a Speed Booster run when its direction is
held, a bonk when not), always end into a run at a slope, or ride the slopes, the lead chose:

> Spark rides slopes

What this fixes:

- **The bonk ledge** of the day's report is 07-20's first mound (16 px of slopes), met by a sideways shinespark from
  the warp room (07-40) through 07-19.
- **In the castle a sideways shinespark rides Aria's slopes** (up and back down, keeping its height above the floor
  and Fusion's straight line otherwise; walls still end it). This replaces, for the spark only, "her shinespark as on
  the station" of 2026-11-12 (`m7-sixth-report.md` 31); on the station Fusion's own rule stands.
- **Disk use is to be kept small** (**Reading**: a standing wish, not only the one cleanup). Generated images and test
  output under `build/` and old worktrees are removed when no longer needed (done 2026-11-18: `build/` from 207 GB to
  15 GB, `.claude/worktrees/` from 95 GB to 16 GB).

## 2026-11-18: the slope ride undone; her area doors; the waterfall one way

> Can you make it so Shinespark charge and speed booster persist when going through area transition doors?
>
> Also, the waterfall needs to be a one-way passage if you don't have the requirements. Currently I can't get back
> through from the other side
>
> Also I'm not sure about that slope change we just made. Samus should hit the slope and transition into a running
> speed boost. Maybe we should undo that one

Asked what should happen at a slope when the spark's direction is not held (a boosted run always, or Fusion's rule:
a run only when held, else the bonk), the lead chose:

> Fusion's rule exactly

What this fixes:

- **The slope ride is undone.** In the castle her sideways shinespark ends at a slope as Fusion's does: a Speed
  Booster run when its direction is held, the bonk when not; the stairs decision of 2026-11-12 stands again
  (`m7-sixth-report.md` 31, 32).
- **Her Speed Booster run and a stored shinespark go through the castle's area doors** (the wooden doors beside the
  transition rooms, which hold the hero while they open and close). **Reading:** "area transition doors" are those
  doors, not the crossings between the castle and the station (`m7-sixth-report.md` 33).
- **The waterfall is one way without the requirements:** from the Forbidden Area's side she passes it with or
  without them; towards it she still needs the Gravity Suit and a Speed Booster run or a shinespark
  (`m7-sixth-report.md` 34).

## 2026-11-18: the second playtest of the Soma mode; the Buer hop; streamline the work

> Notes from testing:
>
> * Red souls feel good so far
> * Haven't gotten to Mega X
> * No big deal on the red X
>
> Things I noticed:
>
> * The canister graphic is weird looking. If you're not able to reproduce the actual canister, then maybe something
>   else that matches the Red/Blue/Yellow/Gray of each soul?
> * The Core-X doesn't spawn more X when hit with a sword (it doesn't damage it, as intended, but it should spawn x
>   pickups)
> * Do any other red souls besides Winged Skeleton break missile blocks? If not, let's make it so all red souls can
>   break missile blocks instead
> * The scarf was listed as armor when it's an accessory
> * Add the text descriptions from Aria to the pickups, and center the text in the boxes.
> * Is is possible to make the color of the text boxes match the color of the souls picked up? If so, remove the "blue
>   soul" description and do that instead
> * Soma can't attack while hanging from a ladder or a ledge, he should be able to, as Samus does
> * Yellow X give 30HP currently, it should be 10
> * Soma doesn't seem to slow down in water
> * The menu is functional but really tough to look at and not as easy to menu as Aria's. Can you make it look nicer
>   or integrate it into the Samus equipment menu?
> * Change text upon using recharge station to "HP and MP refilled"
> * Swords can't hit floor level blocks while crouching
> * Buer doesn't have a sound effect when activated (not a huge deal but would be nice)
>
> Most importantly, I hit a softlock in Sector 2 after picking up Buer because the game assumes that Bombs gives Samus
> the ability to bomb herself in morph ball and get a little jump in ball form to get through little tunnels. What do
> you suggest as a suitible equivalent to get Soma through these gaps? I don't want to do a room edit

> Also, your last workflow took 2 hours just to do a simple X change. That's way too long for something like that.
> Streamline your workflow please

Offered a hop in the slide's body as Samus's bomb bounce (owned and A, equipped and R, or free), and for the menu an
Aria-style page or Samus's menu, the lead chose:

> Equipped, R

> Aria-style page (Recommended)

What this fixes:

- **The Buer hop**: with Buer the equipped blue soul, R in the slide's one-block body (crouched or sliding) bounces
  Soma up by Samus's bomb bounce, in that body, so he can get into the station's one-block holes with a lid over them.
  Buer's own rule runs with it (its wheels, their MP). No room edits for these gaps (`m8-soma-mode.md` 55).
- **His menu becomes an Aria-style page** (look and navigation as Aria's equipment menu), not part of Samus's.
- **All red souls break missile blocks.** Red X colours stay as they are ("no big deal").
- **Small fixes are done fast** (**Reading**): no lanes or workflow for them; batched in one session, the affected
  checks while working and one full suite per batch, a mutation only where a check guards new behaviour, a row per fix
  in the design document instead of a section.

## 2026-11-19: the third playtest of the Soma mode

> * Hitting R again while crouched with Buer on should turn it off
> * Buer doesn't activate bomb pillars like bombs do.
> * Zazabi doesn't grab Soma when he lands on him. Buer should release him like bombs do
> * The slug corpses on the way out of sector 2 after killing Zazabi can't be jumped on
> * Bat movement loses momentum when transform/untransforming. Compare to Aria mechanics and match
> * Soma should unstun in mid air after a certain amount of time, he's falling for too long and getting stunlocked,
>   but in air and water. Maybe apply Zombie Officer effect? Compare to Samus mechanic and discuss
> * Bat shouldn't work underwater
> * Panther shouldn't work underwater
> * Rahab and mysletain don't have their sound effects
> * the sword should be able to break beam blocks. It coudn't break the hidden block in the sector 4 save room for
>   example.
> * The Serris fight is pretty laggy, especially if Slime is thrown
> * Panther isn't consistently breaking speed booster blocks
> * There's some text overflow from the most recent pickup into the recharge room text box

> Work on these issues overnight. Try to keep usage to just another percent or so.

What this fixes:

- **R in a crouch with Buer's wheels out puts them away**, with no hop; with them away it hops as before.
- **Buer's wheels are the station's bomb for pillars** (as for blocks): they set off Fusion's pillars.
- **No Giant Bat and no Black Panther in water**, whatever yellow soul he has.
- **A swing breaks beam blocks at every height of its front**, standing and in the air too (**Reading**: this answers
  the choice left open on 2026-11-18, `m8-soma-mode.md` 55; swings now reveal hidden tanks and open hatches as her
  beam does).
- Zazabi's grab, the stun, the bat's momentum, the cocoons, the two weapons' sounds and Serris's lag wait for the
  lead (`m8-soma-mode.md` 56).

## 2026-11-19: the fourth playtest notes of the Soma mode (answers to the third)

> * Check Fusion's behavior for Zazabi grab and bomb release for Samus and compare. Discuss
> * I think I described this zoro corpse problem poorly. Soma can stand on them fine, but if he presses jump while
>   standing on them, he doesn't gain any height. Standing on one cancels his jump
> * That 5 frame hold when Soma changes back feels wrong. Are you sure this matches Aria? It feels less smooth than
>   the Aria movement
> * Give Soma i-frames until he touches the ground and regains movement. I got combo'd on my last test in a long
>   vertical section. I was hit once, fell down the long tube, and hit two more enemies on the way down, killing me
>   before I ever even regained control. We'll leave Zombie Officer as a true yellow soul ability to be equipped at
>   will.
> * Not the swing sound. Rahab is an ice element weapon that makes an icy sound when hitting enemies (unless they
>   resist ice) . Mysteltain is a holy element weapon that makes a holy sound cue when hitting an enemy (unless resist
>   holy). We will discuss enemy resistances later. They will be roughly tied to sector location
> * Proceed

> It'll be a high priority for you to construct a smoothly controlled menu screen for Soma. Menuing to swap between
> souls in Aria is very streamlined, and this mode will require a lot of soul swapping, so a smooth and easily usable
> menu will be essential

> As similar to the Aria menu as possible

What this fixes:

- **A jump from a Zoro cocoon rises** as from any floor (the cocoons stay solid to stand on).
- **After a hit he is invincible until he has landed and control is back** (in the air and in water); the hit's
  ordinary invincibility still holds on the ground. Zombie Officer stays a yellow soul he equips; it is not used for
  this.
- **The bat's change and change back keep his motion as Aria's do** (re-measured: a direction held carries him on).
- **A weapon's element plays its hit sound** (Rahab's Sword ice, Mystletain holy), by Aria's rule; Fusion's enemies
  have no weaknesses or resistances yet, which the lead will discuss later ("roughly tied to sector location").
- **Zazabi's grab** is for discussion (Fusion's rule written up in `m8-soma-mode.md` 57), not built.
- **His menu is the next high priority**: a soul-swapping screen as close to Aria's own menu as possible, smooth to
  control. This raises the 2026-11-18 point ("an Aria-style page") to the next piece of work.

## 2026-11-19: Zazabi's grab for Soma (answers to `m8-soma-mode.md` 57.1)

> * Only Buer should free him
> * He dies without Buer if he gets eaten
> * Drawn inside the mouth

What this fixes:

- **Zazabi grabs Soma as it grabs Samus** (its open mouth while it falls, every phase but its last) and eats him once
  it lands.
- **Only Buer frees him**: Buer's wheels coming out while he is held do what a bomb's blast does for Samus (Zazabi
  spits him out). No other attack frees him.
- **Without Buer he dies** if he is eaten, as Samus does without bombs.
- **He is drawn inside the mouth** while held.

## 2026-11-19: advanced souls break Super Missile Gerons; the menu first

> Give advanced red souls the ability to break Super Missile Gerons. This will be part of the logic. Souls that can
> break Super Missile Gerons will be:
>
> Balore, Beam Skeleton, Bomber Armor, Demon Lord, Disc Armor, Flame Demon, Giant Skeleton, Gladiator, Killer Mantle,
> Legion, Lightning Doll, Nightmare, Red Minotaur, Skull Millione, Valkyrie, Werejaguar, Weretiger
>
> Also Shadow Knight (blue soul)
>
> Menu first

(The lead's list was one name a line; joined here.)

What this fixes:

- **These 17 red souls and the blue soul Shadow Knight hurt Super Missile Gerons** (Fusion's super-missile weakness);
  the other red souls keep the missile weakness only. The seed's logic counts one of them where Fusion asks for Super
  Missiles at a Geron. Fusion has no Super Missile blocks (its missile blocks take any missile), so blocks are
  unchanged (`m8-soma-mode.md` 57).
- **Order of work: his Aria-style menu first**, then these souls and Zazabi's grab (the 2026-11-19 answers above).

## 2026-11-19: Mandragora as a power bomb

> Also, give Mandragora the same damage power as a power bomb

What this fixes:

- **Mandragora's scream hurts a sprite as Fusion's power bomb does**: 50 health a hit to a sprite weak to power bombs
  (mf `ProjectilePowerBombDealDamage`), in place of its Aria worth on the station's scale. Batched with the Super
  Missile Geron souls, after the menu.

## 2026-11-19: his menu's buttons and first pages

Asked: which buttons open Soma's Aria-style menu and the station map, and which of Aria's pages the first version has.
The lead chose:

> Aria's buttons: START opens his Aria menu; SELECT opens the station's map (Fusion's pause screen).
>
> All four at once: main page, SOULSET, EQUIP, ITEM USE and ABILITY together before you play it.

What this fixes:

- **While Soma is the hero, START opens his menu, SELECT the station's map** (Fusion's pause screen, its sleep page
  on L as now). Samus keeps Fusion's buttons.
- **The first version has Aria's main page (his status) and SOULSET, EQUIP, ITEM USE and ABILITY**, in Aria's look
  and with Aria's controls; SLEEP, CONFIG and ENEMY are left out. The lead plays it when all five are there.

## 2026-11-19: playtest notes during the menu work

> * BOX's hitbox is hittable from the side via phase through. The weak point should only be hittable from above
> * Damage scaling for enemies seems to be off. Some enemies hit really hard, some hit for almost nothing. Need more
>   balance and to respond to Soma's defense values
> * Pause menu must include Soma's stat values
> * Frozen Blue X don't do enough damage, and there's a crazy buzzing sound when they hit Soma. They should immobilize
>   him temporarily, as they do Samus. They also need to momentarily stop moving when hit by a weapon
> * Sword swipes don't immediately and reliably break beam blocks, there's often a delay
> * No sound effect when drinking a potion from the menu
> * Mega-X is very problematic. Make it vulnerable to any weapon. Also needs to take knockback as it does when hit with
>   Samus charge, and the little spines circling the core need to respond as they do to Samus.

What this fixes:

- **His menu shows his stat values** and **using a potion from it plays Aria's sound**: both are part of the Aria-style
  menu (`m9-soma-menu.md`; Aria's main page shows STR CON INT LCK, ATT DEF).
- **BOX's weak point takes his hits only from above**, as it does Samus's (not through its side).
- **Enemies' damage to him is rebalanced and answers his DEF** (the spread between enemies is too wide).
- **Frozen blue X hurt him properly, hold him still for a moment as they do Samus, and stop for a moment when his weapon
  hits them**; the buzzing sound at their touch goes.
- **A swing breaks a beam block at once and every time.**
- **Mega-X takes any weapon**, is knocked back as a charged beam knocks it, and its circling spines answer his hits as
  they answer Samus's.
- Order (**Reading**): after the menu, as the lead's "Menu first" has it, unless the lead starts them apart.

## 2026-11-19: red souls hurt Mega-X too

Told while the batch of `m8-soma-mode.md` 58 was being finished (its soma-weapon-gfx-mars-demo failure to be noted, not
fixed there):

> Commit, note it
>
> Allow red souls to damage Mega Core X as well. That boss will be extremely annoying to fight with few ranged options

What this fixes:

- **His red souls hurt Mega-X** (Fusion's charge-beam-only boss), each soul by its own figure on the boss scale (the
  spear what Samus's missile takes, 10), with Mega-X's reaction to a charged shot (its hurt sound, 60 frames immune, the
  knockback). **Reading:** its circling shields too, as his weapons hurt them.
- **The batch is committed with `soma-weapon-gfx-mars-demo` failing**, recorded as a known failure (`m8-soma-mode.md`
  58): the heavy weapon's picture timing on the MARS demo base is a piece of its own.

## 2026-11-19: playtest notes after the menu

> * Make Blue souls valid damage options for enemies and bosses
> * There's a couple small menu discrepancies. Compare to vanilla Aria. Items in a category aren't shown until the
>   category is selected with A. Also category ordering should have a basis in the most recent soul or item used
>   before. This allows for smooth and quick menuing
> * Graphics are breaking after vising the menu. The Gadora and the ice X disappeared after pausing and unpausing. They
>   were still there, but invisible.
> * The low-health alarm is permanently playing now. It should only play if player health is less than 30HP
> * Rahab's sword needs its visual ice "puff" when hitting non-resistant enemies. Check this for all elements, each has
>   a unique graphic to go with their sound effect
> * After obtaining Galamoth, Ice-X should avoid Soma, and he should absorb them like normal X and gain extra health
>   without being stunned. Compare to vanilla Fusion behavior

What this fixes:

- **His blue souls hurt enemies and bosses.** **Reading:** the blue souls that hurt in Aria (Buer's wheels, Black
  Panther's dash) hurt every station sprite and boss that takes damage, not only those with the Fusion weakness of the
  gate they open (`m8-soma-mode.md` 48); the Giant Ghost and the Giant Bat, which hurt nothing in Aria (measured, 48),
  stay harmless.
- **His menu as Aria's**: a category's items show only once the category is chosen with A, and the cursor starts on
  the soul or item used last; **the station's sprites keep their pictures after his menu** (the Gadora and the blue X
  were invisible after it). The menu's (`m9-soma-menu.md`, its session).
- **Fusion's low-health alarm sounds only while his HP is under 30** (Samus's energy no longer decides it while he
  plays).
- **A weapon's element shows its hit graphic** as in Aria (Rahab's Sword's ice puff, each element its own), with the
  element's hit sound (`m8-soma-mode.md` 57).
- **With Galamoth (his Varia Suit, `m8-soma-mode.md` 33) the blue X flee from him and he absorbs them as other X**,
  gaining health and not held; as Fusion's blue X do with Samus once she has the Varia Suit.

## 2026-11-19: his Ice Missiles are Catoblepas and Cockatrice, with Fusion's freeze

> Just had an idea. There should be some logical equivalent to ice missiles, enabling Soma to freeze enemies and use
> them as platforms. Award Catoblepas and Cockatrice souls as the ice missile equivalent, and impart Fusion's freezing
> effect instead.

What this fixes:

- **On the station, Catoblepas's and Cockatrice's stone is Fusion's freeze:** an enemy they catch is frozen as
  Fusion's Ice Missiles freeze it, and he can stand on it, in place of Aria's petrification. This settles the open
  choice of `m8-soma-souls.md` ("its stone: Fusion's freeze, or nothing").
- **They are his Ice Missiles in the mode's progression.** VERIFIED (`m8-soma-mode.md`, upgrade table): the Ice
  Missiles' place, Sector 5 data room 1 (5/5), gives him Undine today, and Catoblepas and Cockatrice sit in the
  grey-soul canisters of Sector 2 rooms 25 and 50.
- **Confirmed by the lead** ("Yes, all three", asked whether Undine stays there with them): the Ice Missiles' place
  (5/5) gives him **Undine, Catoblepas and Cockatrice**; the two leave their Sector 2 canisters.
- **Reading (to be confirmed):** in the castle the two souls keep Aria's own stone.

## 2026-11-19: the plain and Slash hit effects; the heavy weapon's fix merged

After `m8-soma-mode.md` 63 (element hits only; 61 on its own branch):

> I do want the plain and slash effects, add that and merge the heavy weapons commit as well

What this fixes:

- **Every hit of his blade shows Aria's hit effect**, the plain one when the weapon has no element (Aria's for an enemy
  with no weak element). **Reading:** Slash's own effect is Aria's for an enemy weak to Slash; the station's enemies have
  no weaknesses yet (the lead: "We will discuss enemy resistances later"), so it comes with them.
- **The heavy weapon's turn from IWRAM (68b45fc, `m8-soma-weapons.md` 18) is merged** with the batches of
  `m8-soma-mode.md` 58-60 and 63.

## 2026-11-19: Mandragora at the Wide Core-X, with Hrunting

The lead found the Sector 5 data room's pad down on a return, so the Soma mode's "Sector 5 data room 2" spot, where
Mandragora was placed (`m8-soma-pickups.md` row 11), is never given. VERIFIED (read
`ref/mars-fusion-asm/src/nonlinear/data-rooms.s`): MARS picks a data room's one download by the area alone; area 5
gives `MajorLocation_ARCData`, and `MajorLocation_ARCData2` ("second sector 5 download") is listed only under area
7, which no room of play uses (INFERRED; MARS's Archipelago client calls it "ARC Data Room 2 -- Unused",
`docs/research/02-fusion-randomizers.md` 6). Asked where Mandragora goes instead, the lead answered:

> Wide Core-X, with Hrunting

What this fixes:

- **The Wide Core-X (Sector 3, room 25) gives him Hrunting and Mandragora.** In MARS's location order (vanilla's)
  the second Sector 5 download came right after the Wide Core-X, so his Power Bomb blocks open at about the same
  point as Samus's did.
- **No spot of the Soma mode may be `ARCData2`.** The placement checks gave him each spot's things by a poke, not by
  walking there, which is why this was not seen.

## 2026-11-19: Soma's round 4 with parallel lanes; answers on his open questions; playtest notes

Given an overview of what is open for Soma (`m8-soma-mode.md` 53.5, 55-60; `m8-orchestration.md` 12), the lead
answered:

> Responses to your overview:
>
> * Require a heavy weapon before Mega X
> * Build Zazabi grab and buer release. Low priority so you can backburner it for now
> * Swings are fine for now
> * Red soul strength is fine for now, I'll take notes on it as I play. We need the rest of them built first
> * Remove visible damage numbers
>
> Execute Round 4. Ignore the usage limit and use parallel lanes.
>
> * Add the elemental hit graphics
> * Add item icons in menu
> * add the canister graphic (color coded) - I've noticed that many item check locations are only 1 tile, so let me
>   know if the canister is too big and looks off
> * add core-x weapon spawning x
> * add aria soul descriptions and box colors
> * Add ladder and ledge attacking
> * Fix water slowdown
> * Build level up sign
> * continue building souls
> * add shadow knight
>
> Other notes from my playtesting:
>
> * Soma's position seems to reset when going through vertical room transitions, this is making it hard to make some
>   jumps
> * Can you make Panther flciker like it does in Aria?
> * Change Galamoth description on pickup and menu to "Resist the effects of cold and heat"
> * Disallow weapons to hit wave gates from behind, this behavior should only be allowed for red souls that phase
>   through walls. We'll add this as a logical equivalent to wave beam.
> * There's a small flash when entering the menu. Not a big deal but worth mentioning if it's an easy fix
> * The mind up in sector 5 near the mimic tank is missing its graphic
> * Samus equip menu still has the old black and white soma menu
> * Kagos in sector 5 didn't activate after the data room. Their activation should be tied to aquisision of petrify
> * Can you make Soma look like he's climbing when he's on ladders (vertical and overhead)
> * We haven't seen dive-kick yet. Let's have it be a random soul in the pool. It's a + down in midair should override
>   the midair slide we implemented (the player can turn divekick off if they need to use it). We'll have to make sure
>   Soma can divekick off enemies the same way he does in Aria
> * Shinespark blocks that are hit from straight below: These should be separated logically from horizontal
>   shinespark blocks since Panther can't hit them.  Let's have Hip

(The last note arrived cut off; its end is asked of the lead.)

What this fixes:

- **Mega-X needs a heavy weapon first** (`m8-soma-bosses.md` 8.3, the first of its three choices). **Reading:** the
  Soma mode's fixed placement gives a heavy weapon before Mega-X, and the randomizer's logic will ask for one there.
- **Zazabi's grab and Buer's release** (`m8-soma-mode.md` 57.1) are to be built, at low priority, after round 4.
- **Unchanged for now:** the swings' block points (standing and in the air, only the top point acts) and the red
  souls' strength; the remaining red souls are built first.
- **No damage numbers on the station:** the numbers built in `m8-soma-mode.md` 46 come out. **Reading:** this is his
  hits on the station; Aria's own numbers in the castle stay.
- **Round 4 runs now, in parallel lanes, the usage limit set aside for it by the lead:** `m8-orchestration.md` 12's
  lanes, plus: each element's hit graphic (`m8-soma-mode.md` 60.1); item icons in his menu; the canister graphic,
  coloured by its souls, with a report to the lead if it looks too big at the one-tile spots; a sword's hit on a Core-X
  spawning an X; Aria's soul descriptions and box colours; attacking from a ladder and a ledge; his slowdown in water;
  the LEVEL UP sign (`m8-soma-mode.md` 50); the rest of the souls; Shadow Knight.
- **Playtest repairs in the same round:** his position reset at vertical room changes; Black Panther's flicker as in
  Aria; Galamoth's text "Resist the effects of cold and heat" (pickup box and menu); the small flash as his menu opens
  (if easy); the Mind Up near Sector 5's Mimic tank drawn without its graphic; "Samus equip menu still has the old
  black and white soma menu" (to be read with the lead: **Reading**, the menu page reached while Samus is the hero
  still shows the earlier black-and-white Soma page); his climbing look on ladders, vertical and overhead.
- **Logic rules:** no weapon of his hits a wave gate from behind; only the red souls that pass through walls may, and
  they are his logical Wave Beam. Sector 5's Kagos wake when he gains petrification (Catoblepas or Cockatrice, the
  2026-11-19 entry above), not at the data room. Shinespark blocks struck from straight below are a gate apart from
  the horizontal ones, which Black Panther breaks; what breaks them was cut off ("Let's have Hip": **Reading**,
  Hippogryph), to be confirmed.
- **The dive kick** is an ability placed as one soul of the pool at random. **Reading:** down and A in the air gives
  it in place of the air slide built earlier while it is on, it can be switched off as the ability souls are, and he
  rebounds off enemies as in Aria (to be measured there).

**The lead, the same evening:**

> Instead have Hippogryph break those shinespark blocks and add that to the logic.
>
> * There was a crazy amount of lag in the big room full of Novas prior to the Wide Beam X. I think it was called by
>   all the Novas
> * Implement the Doppelganger feature from Dawn of Sorrow and the Coppersoul QoL. You should be able to message the
>   Diamondsoul workspace and get the code for that feature pretty easily

What this fixes:

- **Hippogryph breaks the shinespark blocks struck from straight below**, and the logic says so (the Reading above,
  confirmed). Black Panther keeps the horizontal ones.
- **The lag in the big room of Novas before the Wide Core-X** (Sector 3) is a repair for round 4: measured first
  (the lead's guess, all the Novas at once, is ASSUMED until then).
- **The Doppelganger:** two soul sets, A and B, swapped on the fly as in Dawn of Sorrow. VERIFIED (read
  `<diamondsoul>/docs/re/qol-options.json`, `enableDoppelganger`): in the CopperSoul QoL patch SELECT swaps the
  sets, UP+SELECT opens the map, and Left/Right in the soul menu switches between A and B.
- **Not copied:** VERIFIED (read `<diamondsoul>/README.md` credits and `docs/QOL-ENGINE.md`): diamondsoul's QoL
  engine writes CopperSoul's own pre-assembled code templates, extracted from dacoyaqi's patcher, which has no
  licence. The lead's licence entry above (2026-11-11) names "no CopperSoul QoL templates", and `THIRD-PARTY.md`
  lists them as read for understanding only. So the code is not taken from diamondsoul; how the feature is built is
  asked of the lead (our own code from the behaviour above, or dacoyaqi's permission as fusecv gave for the relink
  list).

**Asked how the Doppelganger is built, the lead answered:** "Write our own"

What this fixes:

- **The Doppelganger is our own code**, built from its behaviour (above), with Aria's routines read in the ROM by us;
  nothing of CopperSoul's templates is used or read for bytes.
- **Reading:** it is part of round 4; Left/Right on his soul page switches between A and B, as in the QoL patch.
- **Confirmed by the lead** (asked three questions; answers "Yes", "No, it should swap souls, weapon, armor, and
  accessory", "Correct"): it works for Soma **in the castle and on the station**; a set is his **souls, weapon,
  armour and accessory** (two full equipment sets, as Dawn of Sorrow's, more than the QoL patch's souls only);
  **SELECT swaps and UP+SELECT opens the map**, on the station too, where SELECT opens the map today.

## 2026-11-19: the old black-and-white page on R removed

Asked (round 4, lane M; `m9-soma-menu.md` 7.5), after the playtest note "Samus equip menu still has the old black and
white soma menu": while Soma plays, R on the station's map shows the old text page (`src/soma/menu.c`) in place of
MARS's status page (Samus's equipment); should it be removed so R shows MARS's page for both heroes, open his new menu,
or do nothing for him? The lead chose (relayed by the coordinating session):

> Remove old page (Recommended)

What this fixes:

- **R on the station's map shows MARS's own status page (Samus's equipment) for both heroes.** Soma's souls,
  equipment, items and abilities live only in his START menu (`m9-soma-menu.md`).
- **The old page is retired**: its patch and code are built only into a check's mutation that brings it back
  (`m9-soma-menu.md` 8); the checks that drove it now use his START menu or were retired with it.

## 2026-11-19: the dive kick only after a double jump

Asked (lane O2 of round 4, `m8-soma-souls.md` 10): Aria starts its dive kick only after a double jump (measured: DOWN
and A after a plain jump does nothing there; the flag it tests at 0x08017DB2 is set by the double jump and by Zombie
Officer's recovery), while the round-4 entry had DOWN and A in the air override the mid-air slide. Which rule for the
station? The lead (relayed by the orchestrating session):

> Only after double jump

What this fixes:

- **While Kicker Skeleton is switched on, DOWN and A in the air give the dive kick only after a double jump** (Malphas)
  **or after Zombie Officer's recovery from a knockback**, as in Aria; landing and the Hippogryph take that away again
  (Aria's own flag rules, read), and so does the kick's rebound off an enemy.
- **Before a double jump, DOWN and A in the air stay the mid-air slide.** This is now the built rule, not a define; the
  other rule (any DOWN and A in the air) is kept only as the check's mutation `anyair`.

## 2026-11-19: the dive kick's rebound gives the double jump back

Told to lane O2 after the entry above (the station's rebound had kept the double jump spent, so no second kick could
follow before landing):

> The bounce does refresh the jump and the kick, fix that then continue

What this fixes:

- **The rebound off an enemy gives the double jump back**, and through it the kick: A after a rebound is a double jump,
  and DOWN and A after that double jump kick again. VERIFIED against Aria (`m8-soma-souls.md` 10, measured: the
  rebound's flags keep bit 2 clear, so DOWN and A straight after it is the double jump, not a kick; the kick needs that
  new double jump, as the entry above says). On the station DOWN and A straight after a rebound is the mid-air slide
  where the Soma mode builds it, by the entry above.

## 2026-11-19: round 4's lane questions: Yakuza's grab, Mega-X, Bomber Armor's blast, the canister's size

Asked four questions the round-4 lanes raised (lane B: Yakuza, Mega-X; lane O: Bomber Armor; lane P: the canister),
the lead answered:

> * Yakuza's grab: "Hold, wiggle free"
> * Mega-X, any weapon hurts it and a heavy weapon is required before it: "Keep both"
> * Bomber Armor's blast: "it's box, but also any power bomb blocks on screen. Logic change included."
> * The canister drawn whole (16 x 32), its top hidden under a ceiling: "Keep it whole"

What this fixes:

- **Yakuza's grab holds Soma**, as Zazabi's does, and he escapes it with Samus's wiggle (Fusion's own escape from
  Yakuza's grab). Until now his unit ignored the grab (`m8-soma-bosses.md` 9).
- **Mega-X keeps both rules:** any weapon of his hurts it (2026-11-19, "playtest notes after the menu"), and the logic
  still places a heavy weapon before it (`tools/soma_logic.py`, lane B).
- **Bomber Armor's blast** hurts what its own 56 x 40 box touches and **breaks every Power Bomb block on the screen**.
  Bomber Armor is then a Power Bomb gate in the logic (`m8-soma-souls.md` 7).
- **The canister stays whole, 16 x 32**, at every spot, its top behind the ceiling where a block is right above it (9
  of the 25 spots; `m8-soma-pickups.md` 27).

## 2026-11-19: the souls that are his logical Wave Beam; any soul hits a wave gate

> Here's the list of souls that will function logically as wave beam:
>
> Altair
> Arachne
> Axe Armor
> Beam Skeleton
> Demon Lord
> Legion
> Lightning Doll
> NIghtmare
> Siren
> Tiny Devil
> Valkyrie
> Creaking Skull
>
> Allow any soul to hit it, from any angle, just no weapons from through the gate.

What this fixes (it replaces the rule of "Soma's round 4 with parallel lanes" that only red souls passing through
walls may hit a wave gate from behind, and lane O's list built from it, `m8-soma-souls.md` 7.4):

- **In play:** any soul of his hits a wave gate's switch from either side and from any angle. His weapons (the
  swing, a thrown weapon) still never hit it from the gate's far side, through the gate.
- **In the logic:** his Wave Beam is these twelve souls and only these: Altair, Arachne, Axe Armor, Beam Skeleton,
  Demon Lord, Legion, Lightning Doll, Nightmare, Siren, Tiny Devil, Valkyrie, Creaking Skull. A wave gate approached
  from its far side asks for one of them (and wherever else the seed's logic asks for the Wave Beam).
- **Reading (to be confirmed):** a listed soul counts in the logic only once it is built on the station; until then
  the logic does not count it.

## 2026-11-19: after round 4: the one-slot rooms, seeking souls, the dive kick's blocks, enemy resistances

Given what round 4 left open, the lead answered:

> * Stand aside the level up sign in those rooms
> * Target any and all enemies and bosses
> * Yes, breaks blocks but bounces, like candles in aria
> * Will playtest
>
> Enemy Resistances by sector:
>
> Sector 1: Weak to Sword
> Sector 2: Weak to Fire
> Sector 3: Weak to Ice, Resist Fire
> Sector 4: Weak to Thunder, Resist Fire and Ice
> Sector 5: Weak to Fire, Resist Ice
> Sector 6: Resist Dark, Weak to Holy
> Main Deck:
>
> * Zombies weak to Sword and Holy
> * Space Pirates weak to Dark and Holy
>
> Bosses:
>
> * Arachnus: Weak to Sword
> * Zazabi: Same as sector
> * BOX and XBOX: Weak to Thunder
> * Serris: Same as sector
> * Mega Core: Same as sector
> * Yakuza: Weak to Fire, Weak to Holy, Resist Dark
> * Nettori: Weak to Fire, Resist Ice
> * Nightmare: Weak to Holy, Weak to Thunder, Resist Dark
> * Ridley: Weak to Sword, Resist Fire
> * SA-X: Weak to Ice
> * Omega Metroid: Weak to Ice
>
> Poison is meaningless
> Petrify weapons functions as Ice does (not logical). All enemies that Samus can freeze with ice missile are weak to it
> Curse Element: Space Pirates and Kihunters weak to it

Then, while round 5 was being planned:

> I'm going to play round 4, start planning round 5 in the meantime

> The petrify element, you already did Catoblepas and Cockatrice, but I forgot Milican's Sword. We'll leave it out of
> the logic though because it can be tough to aim

What this fixes:

- **The rooms with one free sprite slot** (Main Deck room 35, Sector 3 room 19; `m8-soma-mode.md` 65.8): while a
  canister stands there, the **LEVEL UP sign stands aside**. **Reading:** Shadow Knight and the element hit graphics
  are not named, so they keep the slot as built; to be confirmed in play.
- **The seeking souls** (the Ghost, the Tiny Devil and any other soul that seeks in Aria) may choose **any enemy and
  any boss** on the station.
- **The dive kick breaks blocks**, and he bounces off a block it breaks as he bounces off a candle in Aria. **Open:**
  which of the station's blocks (asked; the lead went to play first).
- **The Readings of round 4** (`m8-soma-mode.md` 65; Axe Armor's afterimages, water without Skula, the climbing look,
  ledge attacks, no hit graphic while Shadow Knight is out, the pickup box's colours and pages, petrify read as either
  soul, Left/Right on his soul page, the Wave Beam's souls counted once built) are judged by the lead in play.
- **Enemies on the station have elements by sector**, with the Main Deck's zombies and Space Pirates, and the bosses,
  as listed. **Sword** is Aria's slashing attribute (INFERRED: Aria's weapons' "Sword" kind; the round-5 lane reads
  Aria's attribute bits to confirm). Weak and Resist take Aria's own effect on damage, measured in Aria first
  (**Reading**). Rahab's ice sound and Mysteltain's holy sound are not played on an enemy that resists that element
  (the lead's earlier "unless they resist"), and Slash's own hit effect now has weaknesses to show.
- **Curse:** Space Pirates and Kihunters are weak to it. **Poison** has no effect on the station.
- **Petrify:** Catoblepas and Cockatrice are his Ice Missiles already (2026-11-19, "his Ice Missiles are Catoblepas
  and Cockatrice"). **Milican's Sword**, the petrify weapon, freezes as the Ice Missile does, and **the logic does not
  count it** ("it can be tough to aim"). **Reading:** "weak to it" is the petrify element: a petrify hit freezes the
  enemies Samus's Ice Missile freezes, and no others.
- **Open (asked, not yet answered):** the bosses not on the list (the Charge, Wide and Wave Core-X, and any other)
  and the Main Deck's other enemies: the sector's rule, or neutral.

## 2026-11-19: round 5's questions answered: the kick's blocks, the cores, the Main Deck, no usage limit

Asked six questions at the end of the round-5 plan (`m8-orchestration.md` 13), the lead answered:

> 1: Beam blocks only
> 2: Core bosses are neutral
> 3: Main deck's other enemies: Weak to sword
> 4: Correct to all
> 5: No usage limit
> 6: Clarify what you mean by this question

What this fixes:

- **The dive kick breaks beam blocks only** (the shot blocks his swing breaks), and he bounces off each as off an
  Aria candle; no bomb, Super Missile, Power Bomb, speed or screw block. In the logic it is a way to break beam blocks
  (INFERRED: it matters where the block is under him, which his swing does not reach, as at the walker's blockers in
  Sector 1 room 10 and Sector 2 room 32, `m8-soma-pickups.md` 24; to be read by lane P).
- **The core bosses not on the lead's list** (the Charge, Wide and Wave Core-X, and any other Core-X) are neutral: no
  weakness, no resistance. **Reading:** Mega Core keeps "Same as sector", as listed.
- **The Main Deck's other enemies** (besides the zombies and the Space Pirates) are weak to Sword.
- **The Readings are confirmed:** weak and resist take Aria's own effect on damage; "weak to it" is the petrify element
  (a petrify hit, Milican's Sword's, freezes the enemies Samus's Ice Missile freezes, and no others); Shadow Knight and
  the element hit graphics keep the one-slot rooms' slot while the LEVEL UP sign stands aside.
- **Round 5 runs as parallel lanes with no usage limit.**
- **SA-X and the Omega Metroid as Soma:** the question is explained to the lead and asked again.

## 2026-11-19: the Omega Metroid as in MARS; a Soma fight in the SA-X's place (asked)

Told what question 6 of the round-5 plan meant (Fusion's last two fights are built around Samus), the lead answered:

> In MARS, the Omega fight is reworked. Omega is weak to all beam attacks, but the flag that allows Omega to be damaged
> is only set once the core X is absorbed in the cutscene. The same behavior should apply here, and the Omega will be
> weak to all of Soma's regular weapons.
>
> For the SA-X. I was wondering. Would it be possible to replace the SA-X with a Soma fight if the player is Soma?
> Ideally the boss would use Soma's sprite, maybe recolored to red or black, and would use all of the same weapons and
> souls that Soma currently carries at the time. Once Soma is defeated, he would turn into the monster from the SA-X
> phase 2, and then the Core-X as normal

What this fixes:

- **The Omega Metroid as Soma follows MARS's rule:** it can be hurt only once the SA-X's core X has been absorbed.
  VERIFIED (read `ref/mars-fusion-asm/src/nonlinear/bosses.s`, `CheckOmegaMetroidVulnerable`: true once `CurrEvent`
  is at `Event_SaxAbsorbed` or later, called from MARS address 0x0801006E). From then on **every one of his weapons
  hurts it**, with its Ice weakness from the lead's table. **Reading:** "regular weapons" are his weapons (the swing
  and the thrown weapons), as Samus's beams; his souls are not named.
- **A Soma fight in the SA-X's place** is the lead's question, answered with what it takes (`m8-orchestration.md` 13);
  whether and when it is built is the lead's choice.

## 2026-11-19: a Soma fight in the SA-X's place, in round 5

Told what the fight takes (`m8-orchestration.md` 13, item 7) and asked which set it copies and whether the SA-X's
other appearances stay, the lead answered:

> 1: The one he's wearing
> 2: Other appearances stay as they are, they shouldn't occur in MARS anyway

> Yes, add it to round 5

What this fixes:

- **While Soma is the hero, the SA-X boss's first phase is a Soma**, drawn with his sprite recoloured red or black,
  using **the set he is wearing** when the fight begins: his weapon, his souls and his figures (not the Doppelganger's
  other set). Defeated, it becomes the SA-X's monster (phase 2) and then the Core-X, as in Fusion. It is built in
  round 5.
- **The SA-X's other appearances** (its chases and encounters) stay as Fusion and MARS have them. The lead: they
  should not occur in MARS. VERIFIED in part (read `ref/mars-fusion-asm/src/nonlinear/bosses.s`, `@CheckSaxShouldSpawn`
  at MARS address 0x0801A916): MARS spawns the SA-X boss only once the required infant Metroids are held and the SA-X
  is not yet defeated, and its fight locks the hatches. Whether MARS removes every chase is not read (ASSUMED, the
  lead's word).

## 2026-11-19: the SA-X's Soma moves as Soma does

Asked whether the Soma in the SA-X's place keeps Fusion's SA-X AI (when it runs, jumps and attacks) or moves as Soma
does, the lead answered:

> Move like Soma

What this fixes:

- **The mirror's behaviour is a new AI that moves as Soma does**: his walk and run, his jumps and their arcs, the
  back-dash, his swing and soul timing, measured from his own movement on the station, not the SA-X's running and
  shooting. Fusion's SA-X sprite still gives the fight its slot, health, hitbox and defeat path (kneel, monster,
  Core-X). The estimate in `m8-orchestration.md` 13 grows by about 1-2 aw (ASSUMED).

## 2026-11-19: Space Pirates and zombies keep their weaknesses in every sector

Lane R's census (round 5) found Space Pirates in Sectors 1, 4 and 5 and a zombie in Sector 1 room 0, outside the Main
Deck the lead named them under. Asked whether they keep their class's weaknesses there or follow their sector's rule,
the lead answered:

> Space Pirates: "Dark and Holy everywhere"
> The zombie in Sector 1 room 0: "Sword and Holy"

What this fixes:

- **A class's rule goes with the enemy:** Space Pirates are weak to Dark and Holy (and Curse) in every sector, zombies
  to Sword and Holy, Kihunters to Curse; the class rule wins over the sector's. Only the Main Deck's "other enemies
  weak to Sword" stays a Main Deck rule. **Reading:** a class's rule replaces the sector's for that enemy (not added to
  it); to be confirmed in play.
- For the record (lane R, measured in Aria's castle): a weakness to Slash alone is x1.25 damage, any other weakness
  x2, a resisted hit takes half, and Curse adds a quarter of the enemy's HP before the multiplier.

## 2026-11-19: Arachne's web does damage only

Lane O (round 5) read Arachne's web in Aria (`SkillArachneUse` 0x08028EC0: it flies on the thrower's arithmetic,
variant 6; on an enemy it plays song 0xD2, throws three bits of debris and stays where it hit for its animation; nothing
in the routine holds or slows the enemy). Asked whether it should also freeze what it hits as the Ice Missile does, the
lead answered:

> Damage only, as Aria

What this fixes:

- **Arachne's web does its damage and shows its picture**, as in Aria, and freezes nothing (`m8-soma-souls.md` 2's open
  line closed).

## 2026-11-20: the lead's notes from playing round 4; round 5 finished overnight; round 6 planned

The lead played round 4's image (`make samus-mode` a854bd7b) and wrote:

> * We need an on-screen indicator of which Doppelganger loadout is selected (A or B)
> * Canisters break by touch, ideally they would break by hit
> * Arachnus's shell doesn't block attacks
> * Stabilizer shells in Sector 1 don't block attacks
> * Water has no splash animation
> * The bulls in sector 1 don't block attacks like they are supposed to
> * Souls don't make sounds like they are supposed to
> * Red souls should have their end lag cancelable with backdash
> * doppelganger should be switchable from the equip menu as well as the soul menu
> * Can you shrink the text to fit it in one banner or does it have to be two banners sometimes?
> * Waiter Skeleton and Killer Doll need to attract enemy aggro.
> * The sound effect of a sword (like the ice puff) should be on hit, not on kill
> * Serris is really laggy
> * Sector 4 overall was very laggy
> * No sound when consuming consumables in the menu
> * Damage scaling is very off, some things hit for 1dmg, some hit for way too much
> * bullet souls in midair despawn if the loadout changes, the bullet itself should persist
> * Galamoth needed to be unequipped and re-equipped after getting it to get it to work
> * If you access the pause menu in Soma's landing pose, the sound doesn't work
> * Mandragora should have the power bomb explosion animation to finish it, and it should hit the entire screen
> * Allow use of catoblepas in midair
> * Is rune ring working? IT didn't seem to grant increased MP regeneration speed
> * The Kagos in Sector 5 are supposed to be gone if you have Mandragora (PBs)
> * Buer killed a Ripper, Rippers are supposed to be immune to everything except Screw Attack
> * Mandragora is too expensive, make it cost 50MP instead
> * Make slide break beam-breakable blocks
> * We need a good charge beam equivalent for bosses. Discuss either a heavy sword requirement and damage allowed (and
>   what sword are included) OR implementing some sort of charged sword attack
> * Hippogryph is missing the head bonk animation and sound
> * Nettori is really laggy
> * Nettori's plasma beam doesn't block attacks
> * Soma can't use Mandragora while crouched (he needs to be able to)
> * Nightmare is super laggy
> * Skula allows fast water movement, but Panther is still not allowed. Skula needs to allow underwater Panter use.
>
> Work on these as well as finishing Round 5 overnight. Begin to plan Round 6 and have that ready to start when I check
> in tomorrow

What this fixes (each note goes to the lane that owns the code, `m8-orchestration.md` 14; a lane checks first whether
round 5's branches already changed it, since round 4's image is what the lead played):

- **What blocks Samus's shots blocks his attacks:** Arachnus's shell, Nettori's plasma beam, the Sector 1 bulls
  (**Reading:** the Motos, whose front turns her beams) and the shells of Sector 1's stabilizers (sprites to be
  identified). **Reading:** where Fusion turns a beam or missile away (a sprite's immunity, a side, a shell), his
  swing, thrown weapons and souls are turned away the same way.
- **Rippers** are hurt only by his Screw Attack (**Reading:** Giant Ghost's body, the soul that breaks Screw Attack
  blocks), as Fusion's Ripper is hurt only by hers; whatever else Fusion lets act on a Ripper (freezing) to be read.
- **Damage scaling:** measured first, hit by hit, against the enemies' HP and Aria's own formula; a plain defect is
  repaired; a balance target the measurement leaves open goes to the lead.
- **A sword's element sound** (the ice puff) plays on the hit, not on the kill.
- **Mandragora:** costs 50 MP; ends in the Power Bomb's explosion; hits every enemy on the screen (**Reading:** as a
  Power Bomb's blast does); usable while he crouches.
- **The Kagos of Sector 5** are gone once he holds Mandragora (his Power Bombs), as they are for Samus with hers.
- **Canisters break by a hit** (his swing, thrown weapons and souls), not by touch.
- **The pickup banner:** shrink the text so that every soul's fits one banner if it can; the lane reports whether any
  still needs two.
- **Galamoth** works at once when got, with no unequip and re-equip.
- **The Doppelganger:** an on-screen mark of the set in use (A or B); switchable from his equip page as well as his soul
  page; a red soul already thrown keeps flying when the set changes.
- **Sounds:** souls make Aria's sounds (red, blue and yellow; round 5's lane O built the red souls' songs, not yet in an
  image the lead played); using a consumable in his menu sounds; the pause menu's sounds work when opened during his
  landing pose.
- **Rune Ring:** checked against Aria's MP regeneration and repaired if it does nothing.
- **Movement:** a red soul's end lag can be cancelled by his back-dash (**Reading**, built by lane E: a ground throw is cancelled on the swing's frames and the soul flies on; corrected the same night: Aria itself cancels no throw with the back-dash, measured by lane E with the spear, Mandragora, the Merman and the Skeleton, so this is the lead's own rule, not Aria's); water splashes as he
  enters and leaves it; Hippogryph's rise bonks on a ceiling with Aria's picture and sound; with Skula Black Panther
  works under water; Catoblepas can be used in mid-air; **his slide breaks beam blocks** (and the logic counts it).
- **Lag:** Serris, Nettori, Nightmare and Sector 4 as a whole are measured (his per-frame cost and Fusion's), the cause
  found, and repaired.
- **Waiter Skeleton and Killer Doll draw the enemies:** **Reading:** while the dish or the doll is out, the enemies that
  go for him go for it instead.
- **A charge beam equivalent for bosses** is a choice for the lead (a heavy-sword requirement, with how much damage the
  other weapons may do and which swords count, or a charged sword attack). The options are written up in
  `m8-orchestration.md` 14 for the lead's answer; nothing is built before it.
- **Round 5 is finished overnight:** the lanes finish their pieces and these notes, lane I merges them, and
  **Reading:** "finishing Round 5" includes merging round 5 into `m1/crossing-prototype` and rebuilding
  `make samus-mode` once the suite is green, as the lead's "Merge and rebuild" ended round 4. Round 6 is planned in
  `m8-orchestration.md` 14, ready to start on the lead's word.

## 2026-11-20: Nightmare's gravity slows Soma; his thrown souls do not fall

Asked whether Nightmare's gravity should slow Soma and make his thrown souls fall, as it slows Samus and makes her
missiles fall (`m8-soma-bosses.md` 10.2 and 10.8), the lead answered:

> Slow soma, but not make thrown souls fall

What this fixes:

- **While Nightmare's gravity is on, Soma is slowed** as Fusion slows Samus there (`gSamusPhysics.slowed`).
  **Reading:** Fusion's rule for her on his own figures: his horizontal move halved, the change of his vertical speed
  at 2/3, his vertical move at most her 1.5 px a frame (the Hippogryph's rise excepted, as her shinespark), his double
  jump kept though Fusion bars her Space Jump (`m8-soma-bosses.md` 10.10).
- **His thrown souls are not changed** by the gravity: they fly as everywhere else.

## 2026-11-20: round 6's questions answered

The lead answered `m8-orchestration.md` 14.1 after round 5 was merged (042a257, `make samus-mode` 65cd5424):

> 14.1 Questions:
>
> 1.) Let's try the charged swing
> 2.) Good
> 3.) Confirmed
> 4.) The primary issue with damage scaling is that Soma's red souls are too strong compared to his weapons. Leave the
> red soul strength where it is and scale up the weapon a little.
>
> * For the crouched mandragora, go with 4, as in Aria.
> * Waiter Skeleton and Killer Doil should attract all enemies that aggro towards Soma, as well as X-Parasites. No bosses
>   affected
> * Nemesis, as in Aria, enemies can't see Soma, they can still hit him
> * Chronomage: Chosen sprites don't run, add negative palettes and held music
> * Killer Mantle: One-shot kill on:
>
> Gold Space Pirates
> Kagos
> Rippers
> Namihe
> Fune
> Gerubus
> Powamp (relevant for logic)
>
> Regular damage on other enemies and bosses
>
> * More OBJ tiles if possible for Red Minotaur
> * Killer doll doesn't do contact damage, only draw
> * Skull Millione hits once per throw
> * Biphron multihits, compare to Aria
> * Persephone: Only sprites with health
> * Sky Fish doesn't cost all his MP, it's just very expensive/second. Luck hardly works in vanilla Aria, so disregard it
> * Killer Fish should only hurt when it swims in water
> * Use Fusion's explosion for the blasts
> * Death's Sickles. 7 if it's not too difficult. Otherwise 3 is ok
> * Panther can kill a Ripper
> * SA-X Monster should only be damaged by charged weapon strikes, Core X should only be damaged by red souls
> * Start Soma with Kicker Skeleton for now so I can experiment with the movement
>
> 7. to clarify. In Aria, red souls can't be backdash cancelled, however, if a red soul is used in-mid air, the player
> can cancel the landing lag by backdashing upon landing. Implement this as in Aria
> 8. Remove any worktrees that aren't needed anymore and are adding clutter
>
> For the charged swing:
>
> Same charge time as Fusion
> Same multiplier as Fusion
> No MP cost
> Works in air and crouched, as Fusion
> Try Fusion charge glow and sound
> Use variant B1 on next playtest

What this fixes (round 6's pieces, `m8-orchestration.md` 14):

- **A charged swing** (option B, variant B1): holding B charges and letting go swings once as Fusion's charged beam,
  with any weapon, at Fusion's charge time and Fusion's charged multiplier, at no MP cost, standing, in the air and
  crouched as Samus charges; Fusion's charge glow and sound tried on him. **The Charge Core-X's spot gives the charged
  swing in place of Vjaya** in the next playtest image, so the randomizer places it where MARS places the Charge Beam.
  Heavy weapons stay as they are (their swing already counts as charged). **Reading:** "the same multiplier as Fusion"
  is Fusion's ratio of the charged beam's damage to the uncharged beam's, applied to his swing's damage.
- **Nightmare's gravity** as built is approved ("Good"); **the Omega's swipe Reading is confirmed** (his HP to 1 before
  its X, his maxima back after).
- **Damage:** his red souls keep their strength; **his weapons' swings are scaled up a little** (lane R's option 3's
  direction, a lower divisor for swings alone). **Reading:** the lane proposes the factor with figures; the lead judges
  it in play.
- **Mandragora while crouched:** option 4, as Aria: UP+B from a crouch stands him and throws in one press; also in a
  one-block tunnel where he cannot stand.
- **Waiter Skeleton and Killer Doll draw** every enemy that goes for him, and the X parasites; no boss. **Killer Doll
  does no contact damage**, it only draws (as built: Aria's doll has no box). **Reading:** an enemy that reaches the
  dish or the doll does nothing to it (Aria's rests its time whatever touches it).
- **Nemesis, as in Aria:** enemies cannot see him (they lose him: the same redirect hook as the dish, his place hidden
  from their AIs); their touch still hurts him.
- **Chronomage:** the chosen sprites' AIs do not run while time stops, with Aria's negative palettes and its held
  music. **Reading:** the chosen sprites are the dish's set, every enemy and the X parasites, no boss.
- **Killer Mantle kills at once** Gold Space Pirates, Kagos, Rippers, Namihe, Fune, Gerubus and Powamps; every other
  enemy and boss takes its ordinary damage. **Powamps count in the logic** (Killer Mantle passes them).
- **Red Minotaur:** more OBJ tiles while it is out, if they can be found (the axe drawn whole).
- **Skull Millione hits once per throw** (confirmed); **Biphron hits as many times as Aria's** (measure, then match).
- **Persephone heals only from sprites with health.**
- **Sky Fish:** its prayer costs a high MP rate per second while he prays, not all his MP; only its STR rise counts
  (LCK disregarded, as it hardly works in Aria).
- **The Killer Fish hurts only while it swims in water** (the leap does no damage, as Aria's).
- **The blasts end in Fusion's own explosion.** **Reading:** the other common-sheet effects (Needles' burst, Flame
  Demon's, the Gladiator's end, the fish's splash) stay out.
- **Death's sickles: seven** if it is not too hard; otherwise three stay.
- **Black Panther's dash kills a Ripper** (as her Speed Booster does), besides Giant Ghost's body.
- **The SA-X's monster** is hurt only by his charged strikes (the charged swing and heavy weapons); **its Core-X only by
  his red souls**.
- **A new Soma starts with Kicker Skeleton** for now, so the lead can try the dive kick's movement (a placement change
  for the playtest; the logic follows the seed).
- **The back-dash, as in Aria:** a red soul cannot be cancelled by the back-dash; after a red soul used in mid-air, the
  back-dash on landing cancels the landing lag. Lane E's ground-throw cancel of the night of 2026-11-20 is replaced by
  this (measure Aria's window first).
- **Worktrees:** those no longer needed are removed (the coordinating session, 2026-11-20).
- Not answered, so the Readings stand: what turns Samus's shots away turns his attacks away; Rippers' other rules; a
  soul thrown before a Doppelganger swap holds the new set's soul back; Mandragora's blast hits once; Kyoma Demon's 187;
  the familiars' targets, chance and door rule; "finishing Round 5" merged it into m1.

## 2026-11-20: round 6's questions answered; a quick batch before the next playtest

Asked after round 6's integration (`m8-orchestration.md` 14.5-14.6; lane I's 5a47e4d, `make samus-mode` 658da293), the
lead answered:

> 1: After I play
> 2: Let's go with 3x on all
> 3: It'll be in the rando pool, it's not important for this playtest
> 4: Keep that
> 5:
> Freeze Soma
> Yes
> Giant Ghost should reflect projectiles
> 6: No, as in Aria is correct
> 7: Only the red souls that Aria allows to throw from a crouch (not sure if any)
> 8: Yes
> Yes
> Yes
>
> Implement this real quick and give me a new playtest image

What this fixes:

- **Round 6 is merged into `m1/crossing-prototype` after the lead plays** its image, not before.
- **The charged swing is x 3** (not Fusion's x 5) against every sprite, bosses included, and for every weapon class,
  heavy weapons included.
- **Vjaya** goes into the randomizer's pool later; nothing for this playtest.
- **The SA-X's monster and Core-X stay on the bosses' scale** both ways (the monster's touch 89).
- **The SA-X's Soma (the mirror):** its Catoblepas **freezes Soma** (**Reading:** as Aria holds the player when
  petrified, freed by wiggling, as Yakuza's hold; the lane measures Aria's own state first); its Alura Une and
  Persephone **heal the SA-X** (**Reading:** by Aria's rule, on the SA-X's own health as its damage is scaled); its
  Giant Ghost **reflects projectiles** (**Reading:** his thrown weapons and red souls that meet the Giant Ghost are
  sent back at him).
- **After an air throw**, every action from the landing frame, as Aria (as built in round 6).
- **In a one-block tunnel**, a red soul is thrown from the crouch only if Aria allows that soul to be thrown from a
  crouch; round 6's reading of Aria's code was that its throw test needs the crouch flag clear (none), to be confirmed
  per soul. If Aria allows none, the tunnel throw of 2026-11-20 is removed and UP+B there is Aria's crouched swing.
- **Powamps:** Giant Ghost and Black Panther pass them (as built); **freezing them counts** in the logic; and the lead
  **approves downloading MARS's logic** to read its Powamp rule (CLAUDE.md: downloads need the lead's approval; this is
  it, for MARS's logic data only).
- **A quick batch:** these changes go in at once and a new playtest image follows; one suite for the batch.

## 2026-11-21: the lead's notes from playing round 6's quick-batch image

The lead played `make samus-mode` 8bab6808 (round 6 with the quick batch, lane I's f7528a8) and wrote, in two messages:

> * Main Deck banner colors messed up when I killed a zombie with it still on screen
> * When Arachnus rolls into the wall, the rumble should knock Soma off the ledge grab
> * The recharge room text is off center
> * Dive Kick has the slow hard fall on landing for any dive-kick. Compare to Aria behavior, there should be no hard
>   fall when dive-kicking from low-height, and using giant bat should instantly cancel any end-lag from a hard fall.
> * Buer and Mandragora (as bomb analogs) should not be able to damage Core-X. Only red souls
> * Curry should break  breakable blocks when it lands on them (compare to Aria behavior, there's a delay on the
>   breakage, as if the plate is so hot it breaks the blocks via heat.)
> * Skeleton doesn't seem to multihit (you may want to do an Audit on multi-hit properties of souls, there seems to be
>   several multi-hits that aren't working)
> * Canisters should be breakable via slide, divekick, and any other ability that has the capacity to do damage.
> * Creaking Skull wouldn't appear when I tried to use it in the BOX fight. This happened with Creaking Skull and other
>   familiar souls in multiple rooms
> * The BOX and XBOX fights are super annoying right now as Soma doesn't have much native ability to attack straight
>   downwards. Widen the opening for the hitbox from above, and make a special case for Dive-Kick. Dice-kick should be
>   logically required in the rando for BOX and XBOX, and I need you to make it so 10 Divekicks kill them (don't make
>   dive-kick way stronger in general, I only want the extra damage specifically on BOX and XBOX.
> * Buer damages Super Missile Gerons and it shouldn't
> * The Rush souls seem to have improperly colored graphics when summoned
> * Sky Fish didn't have a visible graphic when used
> * Alura Une didn't have a visible graphic when used
> * Headhunter and Lubicant don't modify stats yet?

> * Mandragora breaks blocks twice, once on the initial Flash and again on the Power Bomb animation. Have only the
>   single Power Bomb animation do damage, as it does in Fusion
> * The Yakuza slam didn't seem to do damage, also I kinda got stunlocked and instantly got grabbed again after being
>   slammed. I don't know if the slam needs to throw Soma further or he needs more i-frames maybe? Compare to Fusion
> * Hippogryph description "mid-jump" looks like a typo
> * The Auxillary Power station banner turned a weird color when I did a Hippogryph bonk while it was on screen
> * Multi hits don't work with weapons (tested with Cutall), do a multihit audit
> * I still wasn't able to deploy Mandragora when crouched with Up + B (down was not needed to hold because this
>   ability is specific to when Soma is stuck in 1 tile tall gaps). UP + Down is impossible, so never consider that a
>   valid input
> * The soul canister in animals had a broken graphic
> * Air slide is kinda interfering with the Dive-kick/backdash chain movement. Discuss new ways to keep that ability
>   but with a better control scheme?
> * Soma fell through the surface of the water with Undine equipped
> * You shouldn't be able to hippogryph underwater without Skula equipped
> * Chronomage didn't fully freeze enemies, I still had some Space Pirates moving, and their projectile beams didn't
>   freeze
> * Giant Bat doesn't work underwater even with skula equipped - it should
> * The Buer bounce doesn't work underwater with skula? - it should
> * Elfin Robe label has the wrong color
> * The canister at the bottom middle of Eastern Reservoir of upper sector 4 is graphically wrong
> * Big Golem soul did not appear
> * Panther should also break canisters as should all blue souls
> * Add Bomber Armor as an alternate Mandragora. Add it to the logic as another source of Power Bombs, and make the
>   bomb animation match the Power Bomb animation, screen wipe, damage, destroy all blocks etc.
> * BOX and XBOX should be hittable with a charged weapon swing (if it's an overhead swing weapon like Claymore,
>   Broadsword, Joyuse, Claimh, Final Sword, Yatsutsuna, Kunitsuna, Katana etc)
> * Unable to pause while PB explosion is on screen
> * Blue souls not coming out during XBOX
> * No heavy weapon weakness rule for charge beam. Only the charged shot should act as charge damage for charge weak
>   enemies
> * Nightmare was another soul that seemed to be missing multi-hits
> * I had a softlock when Ridley grabbed Soma, he got like grabbed in a flinching animation and wasn't taking damage
>   but also couldn't move and Ridley wouldn't let him go, I had to reset
> * Giant Ghost should break all the same blocks that Screw-Attack can, Giant Ghost also isn't reliably breaking blocks
>   on contact
> * Giant Ghost should insta kill any enemy that Soma touches while it's on
> * The Giant Skeleton, Quetzacotl etc pickup message has bad text
> * Gladiator seems to have slightly broken behavior and graphics
> * Demon Lord shoots only one ball? Shouldn't it be 3? Compare to Aria

What this fixes (the lanes and their order are set when the lead confirms the list; `m8-orchestration.md` 15):

- **Corrections of round 6:**
  - **Mandragora in a one-block gap:** UP+B there throws Mandragora from the crouch (DOWN not held: the move is for a
    hero stuck in a gap one tile tall), as the lead's option 4 of 2026-11-20 said. The quick batch removed it on the
    lead's answer that only souls Aria allows may be thrown from a crouch; **Reading:** that answer was about the other
    red souls, so Mandragora's gap throw comes back and the others stay as Aria. **UP and DOWN together are never an
    input** (the round-6 DOWN+UP+B case is removed).
  - **Only the charged swing is charge damage:** a heavy weapon's swing no longer counts as Fusion's charged beam
    against a charge-weak sprite. **Reading** (to confirm): this also reaches Mega-X (whose "any weapon" rule of
    2026-11-19 and heavy-weapon logic rule would give way to the charged swing alone) and the SA-X's monster (charged
    swing only).
- **Multi-hits:** an audit of every weapon's and soul's hits against Aria's (Cutall, the Skeleton, Nightmare named),
  then repairs.
- The rest as the lead wrote them; Readings are marked where each is built.

## 2026-11-21: the list is complete; the air slide by context; the charged swing alone is charge damage

Asked whether the notes above were complete, how the air slide should be controlled, and whether "only the charged
shot" reaches Mega-X and the SA-X's monster, the lead chose:

> "Done, start the batch"
> "Context slide (Recommended)"
> "Yes, charged swing only"

What this fixes:

- **Round 6 is merged into `m1/crossing-prototype`** (the lead played it: "After I play"), then the notes above go to
  the lanes owning the code as one fix batch, one suite, a new image.
- **The air slide by context:** DOWN+A in mid-air slides only when an opening one tile tall is right ahead at his
  height (the air slide's only use); everywhere else DOWN+A is the dive kick, after a rebound too. No new button.
  **Reading:** "right ahead" is the slide's own reach from where he is; the lane measures how far that is.
- **The charged swing alone is charge damage:** Mega-X, its shields and the SA-X's monster take only the charged
  swing (Mega-X's "any weapon" rule of 2026-11-19 and the heavy weapons' charged rule end); the logic asks for the
  charged swing before Mega-X instead of a heavy weapon.

## 2026-11-21: a go-mode save for the final sequence

> Also, I ended the playtest at the Operations Deck where the SA-X fight is supposed to start. I had collected
> everything, but since it was a MARS build with no Metroids or Metroid requirement, the final boss wouldn't spawn. I
> saved at the operations deck save room. Along with the next playtest image, can you provide me a save file that's set
> to Go-mode so I can test the final sequence?

What this fixes:

- **Why the SA-X boss did not come** in the playtest image is found and repaired: MARS spawns it only with the
  required infant Metroids held (`@CheckSaxShouldSpawn`, MARS address 0x0801A916, read in round 5); the playtest seed
  places no Metroids. **Reading:** a seed with no Metroid requirement reaches go mode without any (the requirement's
  count 0, or what else MARS needs set), so the final sequence can be reached in play.
- **With the next playtest image, a save file for it** (lane S, made through the tracer from that image, never
  committed): Soma as the hero, everything the seed places collected, go mode set, saved at the Operations Deck's save
  room by the station's own save (a commit), checked by Continue: he arrives there and the SA-X fight begins when he
  walks in.

## 2026-11-21: the go-mode save at level 30; go mode without Metroids for both heroes

Lane S found why the SA-X boss did not come: `make samus-mode` is built on the bare MARS base, whose Metroid counts
(5, 4 required) stay as the base patch has them, and the Soma mode's pickups give no Metroid; it repaired it in the
playtest images only by pointing MARS's five reads of the required count at a 0 (`m12-sax-soma.md` 15). Asked what the
go-mode save should give Soma (made at level 1 with New's equipment) and whether the zero requirement should hold for
Samus too, the lead chose:

> "Level 30, best gear on (Recommended)"
> "Both heroes (Recommended)"

What this fixes:

- **The go-mode save** gives Soma the experience for level 30 (Aria's own table) and his strongest weapon, armour and
  accessory equipped; his red, blue and yellow souls are left to the lead.
- **Go mode needs no Metroid** in the playtest images, for Samus as for Soma.

## 2026-11-21: the playtest batch's questions answered

Asked the questions of `m8-orchestration.md` 15.1 with the batch's image (lane I's 683ab2d, `make samus-mode` 6b11c12c)
and its go-mode save, the lead answered:

> Mega X: No, lets go only with charged weapon shots actually
> Panther: Match hitbox to Aria
> Witch: Match Aria
>
> Go mode save: Give Soma all souls, all equipment, all items, Hundred% save
>
> Black Panther: Not kill Gerons
>
> Charged multi hits: Only the first hit
>
> Giant ghost kills: Correct
>
> Bosses: Correct
>
> Canisters: Yes, lets try it
>
> Hippogryph: That's funny. In that case leave it
>
> Gerons should be included in logic
>
> Dive kick: Only a double jump after a rebound, no dive kick on a single jump
>
> Curry: Make it break after 41 frames instead
>
> Yakuza grab: Match to Fusion
>
> Keep the damage
>
> Sounds fine for now
>
> Correct
>
> Correct

What this fixes (the second small batch; one suite):

- **Mega-X and its shields take only the charged swing:** his red souls no longer hurt them either (lane C's Reading
  rejected).
- **Black Panther's hit box is Aria's** 48 x 48 (12 px behind to 35 in front, 40 up to 7 below), not his body.
- **Witch sends a bolt per repelled shot**, as Aria's.
- **The go-mode save** gives Soma every soul, every weapon, armour and accessory, and every item (Aria's whole lists,
  not only what the seed places), and is a 100% save: **Reading:** every item of the station (every tank, every
  ability) collected as well, level 30 and his best gear on as before.
- **Black Panther's dash does not kill Gerons** (as built).
- **A charged swing of a multi-hit weapon is charged on its first hit only**; the later hits are the swing's ordinary
  worth.
- **Giant Ghost's kills** (both Gerons, Arachnus's body: what Fusion's screw attack kills) are **confirmed**.
- **A boss's need gates its whole room** in the logic: **confirmed**.
- **Canisters in rooms whose sprite set fills every slot** borrow the message box's slot: **tried** as built.
- **Hippogryph's text:** Aria's own string says "lid-jump"; the lead: "In that case leave it". **Reading:** the
  station shows Aria's own text again (the round-6 change to "mid-jump" is undone).
- **Gerons are modelled in the logic**, as the Powamps are (what passes each kind).
- **The dive kick needs a double jump, or comes right after a rebound; never on a single jump** (lane E's Reading
  rejected). **Reading:** "Only a double jump after a rebound" is read as the rule before the playtest batch: the kick
  after a double jump, and again straight after a rebound; the logic keeps Kicker Skeleton with Malphas.
- **The curry breaks a block 41 frames after the dish lands** (one of Aria's hit spacings), not 123.
- **Yakuza's grab as Fusion's:** after the slam he is not grabbed again sooner than Samus would be (**Reading:** the
  grab's test uses Samus's height for him).
- **Yakuza's slam keeps its damage** (289 on the boss rule).
- **B.O.X.:** "Sounds fine for now", **Reading:** B.O.X. goes on `boss.c`'s list as X-B.O.X. is (its hits and touches on
  the bosses' scale).
- **"Only red souls" also stops the dive kick hurting a Core-X:** **confirmed**. **The B.O.X. opening** (its size, "from
  above" as his feet over the centre's top): **confirmed**.

## 2026-11-21: the notes from playing the second batch's image; fix and merge

The lead played `make samus-mode` cb304971 with its 100% go-mode save and wrote:

> I've played, here's the notes, fix and merge:
>
> * Add the Hard Mode and Boss Rush items and Chaos Ring to the 100% file and to the rando pool. The Chaos Ring should
>   be very rare
> * Mimic Soma's sword attacks don't seem to knock back correctly
> * Mimic Soma needs to be able to switch weapons and souls mid fight. If the player swaps weapons or Souls, Mimic Soma
>   should as well
> * The SAX graphic is broken in the Omega cutscene
> * Soma does a weird slide to the back of the room after he gets hit by the Omega for all his HP but 1, can you make
>   that look more natural?
> * The Timer graphic looks messed up in the final boss
> * The Omega should always do 100HP of damage per slash during the regular fight portion
> * The warp tunnel graphic of the ship looked a little wrong
> * The transition from Mimic Soma to Monster second phase could be smoother
> * The Mimic's Cockatrice should freeze Soma like petrify does in Aria
> * The Mimic's weapon didn't work when I used the handgun
> * The Mimic's Chronomage didn't freeze me. A full freeze feels unfair so let's go with a slowdown instead

What this fixes:

- **Both playtest batches are merged into `m1/crossing-prototype`** (acd5f3c, the tested cae016d's code; `make
  samus-mode` cb304971, VERIFIED rebuilt in the main checkout), and this third batch is merged when its suite is green.
- **Aria's Hard Mode and Boss Rush items and the Chaos Ring** go into the 100% go-mode save and the randomizer's pool,
  the Chaos Ring very rarely. **Reading:** the items Aria gives only in its Hard Mode and Boss Rush, read from its data;
  the Chaos Ring's effect (MP refilled every frame, as lane M2 found Aria does) is built with it.
- **The mirror (the SA-X's Soma):** its sword hits knock him back as his own hits knock back an enemy (**Reading:** as
  Aria's sword knocks back Soma, compared with Aria); it changes weapon and souls when he does, mid-fight; its
  handgun (and every weapon class) works; its Cockatrice petrifies him as Aria's petrify does (as its Catoblepas
  already does); its Chronomage slows him (not a full freeze, which the lead finds unfair; **Reading:** a slowdown of his
  moves for the soul's duration); its passage to the monster's second phase is smoothed; the SA-X's picture in the
  Omega cutscene is repaired.
- **The final sequence:** the Omega's swipe that takes him to 1 HP ends in a natural fall (**Reading:** his own hurt
  pose and knockback, not a slide across the room); the Omega's regular slashes do 100 HP each; the escape timer's
  picture is repaired; the ship's warp tunnel picture is repaired.

## 2026-11-21: the third batch's questions answered

Asked the questions of `m8-orchestration.md` 15.4 (lanes P, S and B of the third batch), the lead answered:

> * I didn't see those items in that save
> * Yes
>
> Half speed is good
> No, only the Mimic
> Yes
> More reach
>
> Kneel at once
> Correct
> That's acceptable
> Correct

What this fixes:

- **The nine items (Aria's Hard Mode and Boss Rush items and the Chaos Ring) did not show in the 100% save the lead
  played**, though the save gives every weapon, armour and accessory: a fault to find and repair (in the save or in his
  menu), so that the next save shows them.
- **The pool's rule is confirmed:** the Chaos Ring in 1 seed in 32, the nine in the surplus MP items' spots.
- **The mirror:** its Chronomage's **half speed is confirmed**; **Aria's quarter-HP throw stays the mirror's alone**;
  its Chronomage **also shows Aria's negative palettes**; its **Cockatrice gets more reach** (**Reading:** it throws from
  further off than Aria's short downward beam allows, the beam aimed at him).
- **The final sequence:** after the Omega's throw he **kneels the moment he lands**, as Samus does; **100 HP a slash
  whatever his defence**, the **missing pictures during the escape**, and **the gunship's beam as the "warp tunnel"**
  are confirmed.

## 2026-11-21: final playtest notes

The lead played `make samus-mode` 030063c7 (the third batch, merged into m1 at 13eaca7) and wrote:

> Final playtest notes:
>
> Implement the Giant Bat form easter egg abilities:
>
> * With Bat and Giant Bat equipped, the player can press attack while in bat form to trigger the Bat ability
> * With Blue Crow, Giant Bat, and Red Crow equipped, the player can press attack while in bat form to trigger the Blue
>   Crow throw
> * With Flame Demon, Giant Bat, and Succubus equipped, the player can press attack while in bat form to trigger the
>   Flame Demon throw
>
> The Death Sickle sprite looks wrong
>
> Mimic Soma has a habit of flying up really high offscreen and then dropping directly on the player with an attack
> without warning, doing pretty unavoidable damage. Curb this behavior please
>
> The Omega Metroid's weak point is quite hard to hit with most weapons, open the hitbox a bit so that straight weapons
> like Rahab's Sword are more viable

What this fixes (a fix batch, one suite, then merged into m1 as the previous batches were):

- **The Giant Bat's easter eggs, as Aria's:** in the Giant Bat's form, the attack button throws the Bat's soul with Bat
  (red) and Giant Bat (blue) equipped; Blue Crow's throw with Blue Crow (red), Giant Bat and Red Crow (yellow); Flame
  Demon's throw with Flame Demon (red), Giant Bat and Succubus (yellow). Measured in Aria first (where from, which way,
  their costs).
- **Death's Sickle's picture** as Aria draws it.
- **The mirror** no longer rises off the top of the screen and drops on him with an attack: **Reading:** it stays on the
  screen (its jumps and flights capped so it is seen), and an attack from above is shown before it lands (as his own
  air attacks are), so it can be avoided.
- **The Omega Metroid's weak point** takes a straight weapon's swing more easily: its box opened a little for his
  swings (Rahab's Sword and the other thrusting and straight weapons), measured against Samus's beam's reach.

## 2026-11-21: Valmanway in the pool and playable

Told by lane W that Valmanway (Aria's class 5, the whip sword) is not drawn on the station, the lead answered:

> Valmanway should be in the pool as well and playable

What this fixes:

- **Valmanway is in the randomizer's pool** (already so since lane P's third batch: a Boss Rush prize, row 120 of the
  playtest seed).
- **Valmanway is playable on the station:** drawn as Aria draws it, and its attack (its reach, its hits, its multi-hits
  as lane R measured: one) as Aria's, for him and for the mirror. Built into the final notes' batch before it is merged.

## 2026-11-21: the final notes' batch accepted as built; next, the combo randomizer

Told the final notes' batch's results and questions (`m8-orchestration.md` 15.5: the Omega's opening and its Readings,
the mirror's height line, tell and camera case, Valmanway and the mirror's whip), the lead answered:

> That all sounds good as is, complete the final merge and then we'll discuss the next phase of completing the combo
> randomizer

What this fixes:

- **Every open question and Reading of 15.5 is accepted as built:** the Omega's opening 20 px, for his souls too,
  crouched swings still missing it; the mirror's whole body on screen, its 16-frame tell, the camera case left as is;
  Valmanway as Aria's, and the mirror's whip in its attack state.
- **The final merge:** the final notes' batch with Valmanway goes into `m1/crossing-prototype` once its suite is green.
- **Next:** the lead and the coordinating session discuss the next phase, completing the combined randomizer.

## 2026-11-21: the combined randomizer: scope, sources, pool, crossings and name

Asked the seven questions that open the randomizer phase (architecture.md section 12), the lead answered:

> 1: The full version. I envision swaps being allowed strictly at Save Rooms in either game. Both heroes everywhere.
> 2: Randovania's Fusion Database should be good. That's what MARS is based on anyway
> 3: You should be able to get logic via Fuse's randomizer, we have permission
> 4: Your call on this one, whatever you think is best
> 5: One pool for both games of all of the items of both games. If Soma picks up a Samus item, that item simply goes
> into Samus's inventory to be used by her after a swap. Same with vice versa with Soma
> 6: The crossing links will exist at elevators and sector tubes for Fusion and area transition hallways for Aria. There
> should be custom options allowing the player to choose how random they want the swaps to be. For a default rule to
> start, lets include every Aria transition, all of the numbered tubes that separate sectors, and the 6 main sector
> elevators
> 7: The combined game is called Metroidvania: Aria of Fusion Randomizer

What this fixes:

- **Scope: the full version** (architecture.md M7): both heroes everywhere, **swaps allowed only in save rooms**, in
  either game (Fusion's save stations, Aria's save rooms). The swap rule stays seed data (CLAUDE.md), its default "save
  rooms only".
- **Fusion's logic comes from Randovania's Fusion database** (the source MARS is built on), through a converter.
  **Reading:** this is the lead's approval to download that database (Q2's item for it), pinned at a commit and
  recorded in `THIRD-PARTY.md`; GPL-3.0, compatible.
- **Aria's logic comes from Fuse's randomizer** (fusecv's Aria of Sorrow Randomizer 2), with fusecv's permission as
  the lead relays it, as the relink lists and the item logic of 2026-11-17 already are (`third_party/`): credited, not
  relicensed. CLAUDE.md's "reference only" line for fusecv's data and logic is changed to match.
- **The generator's language is the coordinating session's choice: Python** (AD-23 settled): every tool of the
  project is Python, MARS's patcher and Randovania are Python, and an Archipelago world is Python; a browser front end
  can run it later (Pyodide) if wanted.
- **One item pool for both games**, every item of both. **A foreign item goes to the other hero:** a Samus item picked
  up by Soma goes into Samus's inventory (hers to use after a swap), and a Soma item picked up by Samus into his.
- **Crossings:** at Fusion's elevators and sector tubes and Aria's area transition hallways. **Options let the player
  choose how random the crossings are;** the **default** includes every Aria area transition, all the numbered tubes
  that separate sectors, and the six main sector elevators. **Reading:** "how random they want the swaps to be" in the
  lead's sentence about crossing links is read as the crossings' randomness (which ends are shuffled and with what);
  the swap rule's own option is the save-room rule above.
- **The combined game's name: "Metroidvania: Aria of Fusion Randomizer".** The GBA header's 12-character title and
  4-character game code are proposed in the phase's plan for the lead to confirm.

## 2026-11-21: the combined randomizer's goal, its point of no return, and save rooms

The lead first proposed a goal running through Fusion's endgame and then Aria's; asked about returning to the
station after its destruction, the lead set the order (two messages):

> That's a tough one, since the castle is interlaced with the station, it would be narratively poor to include those
> areas after the station is "destroyed."
>
> What about this:
>
> First, the player has to find all the books and required souls (the vanilla required souls are Flame Demon, Giant
> Bat, Succubus, but we will randomize these). The player will defeat Graham, but be told that there's another evil
> they must defeat before they can access the Chaotic Realm. Then they must find all the Metroids, go to the Station,
> defeat the mimic, start the destruct sequence, defeat the Omega, get on the ship, fly to the room right before the
> Julius fight (which had previously been inaccessible), fight Julius, enter the Chaotic Realm, and defeat Chaos. The
> player will not be able to return to the rest of the Garden, castle, or station, once they've initiated the destruct
> sequence on the station. Does that make sense and sound cohesive?

Asked the details, the lead answered:

> 1: Correct. It should be shown on the books. Fuse rando already does this. For example, if the game randomizes the
> required red to be Gladiator, but it's also randomized the Gladiator soul to be held by Biphron, the red book would
> say Gladiator (Biphron)
> 2: Either Graham or the Metroid hunt can come first or be intermixed, and the Mimic fight go-mode will not trigger
> until both and all are finished
> 3: Yes, I meant to ask about that, make the ship a recharge room by default and add a dialogue box with an option to
> save, swap characters, or return to the castle
>
> In regards to the finale hero, leave Save Rooms usable during the escape and the final castle sequence so the player
> can still swap. There's a save room after the Julius fight, three in Chaotic realm total, so the player will still
> be able to swap during the end game. Death will just always return the player to the most recent save

What this fixes (the default goal; `m14-randomizer.md` 6):

- **Graham's three souls are rolled per seed**, one red, one blue and one yellow, as Aria's vanilla Flame Demon, Giant
  Bat and Succubus are. **The books show them**, as Fuse's randomizer does: the soul and, in brackets, who holds it
  (e.g. the red book: "Gladiator (Biphron)").
- **The order is free between Graham and the Metroid hunt** (either first, or intermixed). Graham defeated with the
  souls equipped gives a message that another evil must be defeated before the Chaotic Realm opens.
- **Go mode, the mimic's fight (the SA-X, or the SO-X when Soma is the hero), starts only when both are done:** Graham
  defeated with the souls, and every Metroid found. Then: the mimic, the destruct sequence, the Omega, the ship.
- **The ship is a recharge room by default, with a dialogue: save, swap characters, or return to the castle.** After
  the destruct sequence it flies to the room before Julius's fight, which is sealed until then; then Julius, the
  Chaotic Realm, Chaos (the seed's end).
- **The destruct sequence is the point of no return:** after it, the rest of the castle, the Garden and the station
  cannot be reached. **Reading:** the generator places everything the finale needs (the Omega, Julius, Chaos) where it
  is collected before the destruct sequence.
- **Save rooms stay usable during the escape and the final castle sequence**, for saving and swapping (Aria's save room
  after Julius and the Chaotic Realm's three). **Death always returns to the most recent save.**

## 2026-11-21: Arikado's message; save rooms, the start and the header; round R1 started

> Arikado shoud deliver that message after Graham is defeated, not Graham himself
>
> 1: Yes
> 2: Leave the character select option for who to start as. Samus will spawn Samus at her ship and Soma will spawn Soma
> at the castle
> 3: That's fine
> 4: Go for it, I believe in you!

What this fixes:

- **Arikado, not Graham, delivers the message** after Graham's defeat (another evil must be defeated before the
  Chaotic Realm).
- **Every save room in both games gets the same dialogue as the ship:** save, or swap characters (the ship adds
  return to the castle).
- **The start is the character select** of the new/continue screen: New as Samus starts her at her ship, New as Soma
  starts him at the castle's start.
- **The header:** title `AOF RANDO`, game code `AOFE` (checked unused by any released game before it is used).
- **Round R1 starts** as parallel lanes (`m14-randomizer.md` 4), the usage limit set aside as in rounds 4 to 6.

## 2026-11-21: the final product is a randomizer web page

> The final product will be a randomizer webpage that's sharable with the community. Would it be best to require the
> user to upload there own dumped ROMs of both games? Is that practical for you to design?

What this fixes:

- **The randomizer ships as a web page** the community can share; the command-line tools stay for development.
- **Reading (the coordinating session's recommendation, awaiting the lead):**
  - The player selects their own dumps of both games. The page checks them by SHA-1 and builds the image in the
    browser. The ROMs are never uploaded to any server.
  - The page is a static site, with no server.
  - The page and its files carry none of Nintendo's or Konami's bytes. A build check proves that.
  - Python runs in the browser (Pyodide), so the generator and patcher are not rewritten.
  - Our GBA code is built once and shipped as our own patch. Each seed's data is written into fixed tables at patch
    time, so the browser needs no compiler.
  - Seeds are shared as a code (settings plus seed): the same code and the same ROMs give the same image byte for
    byte.

## 2026-11-21: the web page planned; fusecv on the page, Cloudflare Pages, Pyodide

> Yes, plan it

> 1: Yes, Fuse gives full permission, and he'll be credited on the public site
> 2: We hosted the last project on Cloudflare Dev page, will that work again?
> 3: Sounds good

The three answers are to the coordinating session's questions: 1 fusecv's permission for the public page, 2 the
hosting, 3 the Pyodide download.

What this fixes:

- **The web page is planned** as round R3 after the patcher (`m14-web.md`). The patcher is shaped for the page in R2
  (W0).
- **fusecv's relink list and randomizer logic may be published on the public page**, with fusecv credited on the page
  itself.
- **The page is hosted on Cloudflare Pages.** **Reading:** "Cloudflare Dev page" is Cloudflare Pages (`pages.dev`
  addresses), as for the lead's last project.
- **Pyodide's download is approved** for R3 (its release files, and Node's package of it for the page's checks),
  pinned and recorded in `THIRD-PARTY.md`.
- **The browser approach of the previous entry is confirmed:** no Reading is left there.

## 2026-11-21: MARS used as needed; the page remembers ROMs and shows the title art

> 1: Why do our rules forbid it if GPL allows it with credit? We should just use it as much as we need, with credit of
> course
> 2: Sure
> 3: Sure

The three answers are to `m14-web.md` 6's open questions: 1 MARS on the page, 2 remembering ROMs, 3 the title art.

What this fixes:

- **MARS's code and data may be used and copied as far as the project needs**, with credit: under `third_party/mars/`,
  credited in `THIRD-PARTY.md` and on the web page, kept under its own licences (GPL-3.0; its art CC-BY-SA-4.0). This
  replaces CLAUDE.md's "Copy nothing from the patcher or its data" (an earlier session's caution of 2026-11-11, never the
  lead's rule). The no-ROM-bytes rule still holds: a MARS file is scanned against both ROMs before it is committed (the
  base patch was, and carries none).
- **The page may remember the player's ROMs** in the browser's own storage, when the player ticks the box (off by
  default).
- **The page shows the lead's title picture** (`art/`).

## 2026-11-21: the generator's eight questions; playtest notes; the SO-X ending

> 1: Yes
> 2: Enemies can hold any item, use Aria's drop rates always, if a soul is required for logic, guarantee it gets placed
> in a canister
> 3: Yes
> 4: Samus still has access to Soma's soul menu, so just ensure that whatever player is active, has the right souls
> equipped
> 5: No hints besides the book saying what soul it is and what enemy holds that soul. Every required book soul should
> have that soul placed in a canister somewhere
> 6: Yes
> 7: Yes
> 8: Yes
>
> More notes from playtesting:
>
> * Space Pirates still don't freeze during Chronomage, including their lasers
> * Red Minotaur messed up Ridley's graphics during his fight when used
> * I hippogryphed into two Space Pirates while using Giant Ghost, the first pirate died on contact as it should, but
>   the second one traded a hit with Soma as it died.
> * Giant Ghost doesn't seem to reflect projectiles like pirate lasers and Scizer balls, he took damage when he should
>   be immune
> * Power bombs are not supposed to activate wave gates
>
> Larger idea: When the SO-X turns into the blue core X at the end of the Mimic Fight, Soma needs to attempt to collect
> it in order for it to make its escape. When Soma comes near it, have it stun him and steal all his souls and leave,
> using the same animation that Chaos Phase 1 uses to steal all his souls. Disallow all soul use from then until Soma
> reaches the Omega fight. Instead of the SA-X, have the SO-X run in, attack the Omega with Lightning Doll, and then
> get swiped. When he gets swiped, make him explode into all the souls which fly out of him and back into Soma, which
> gives him his souls back and makes the Omega vulnerable to finish the fight

The eight answers are to the generator's questions (`m14-seedspec.md` 10): 1 Kicker Skeleton, 2 enemy drops, 3 Samus's
kills, 4 Graham, 5 the books, 6 the Ice Beam, 7 the Metroid count, 8 shared keycards, Metroids and books.

What this fixes:

- **Kicker Skeleton goes back into the pool.** Grave Keeper stays his from New.
- **An enemy's drop may hold any item of either game**, dropped at Aria's own drop rate for that enemy (never
  certain). Every enemy's drop is a location.
- **A soul the logic needs is placed in a canister**, never only at an enemy. **Reading:** a canister is any fixed
  item spot that is not an enemy's drop: Aria's soul canisters and pickups in the castle, and the station's spots,
  which Soma sees as canisters. **Reading:** the same holds for every item the logic needs, of either game: a drop
  is by chance, so the fill puts only items the logic does not need at enemies.
- **Samus's kills in the castle give drops**, souls included; a soul goes to Soma's inventory as a foreign item.
- **Graham's condition is the souls equipped by whichever hero is active.** Samus has Soma's soul menu, so she can
  equip them too. Either hero may win Graham's event, and swap rule 0 (never) works from either start.
- **The books are the only hints:** each book names its soul and the enemy that holds it, e.g. "Gladiator (Biphron)".
  Each of Graham's three souls is also placed in a canister somewhere, unhinted. **Reading:** the enemy the book names
  holds the soul as its drop at Aria's rate, and the canister holds a second copy, so the goal never depends on a
  drop's chance.
- **The Ice Beam stays in Samus's pool.**
- **Five Metroids by default.**
- **Keycards, Metroids and books are shared:** whoever picks one up, both heroes have it.
- **Playtest notes, to fix in a batch:** the Space Pirates and their lasers freeze under Chronomage; Red Minotaur leaves
  Ridley's graphics alone; with Giant Ghost on, a Hippogryph into two pirates kills both without a hit traded; Giant
  Ghost reflects projectiles (the pirates' lasers, the Scizers' balls) and Soma takes no damage from them; a Power Bomb
  does not activate a wave gate.
- **The SO-X ending (round R2):** at the end of the mimic fight, when Soma comes near the blue core X, it stuns him,
  takes all his souls with the animation Chaos's first phase uses, and leaves. He has no soul use from then until the
  Omega fight. There, in the SA-X's place, the SO-X runs in, attacks the Omega with Lightning Doll and is swiped; he
  bursts into all of Soma's souls, which fly back into Soma, and the Omega becomes vulnerable to finish the fight.

## 2026-11-21: the swap lane's seven questions

> 1: Fade is fine, keep the facing
> 2: Keep swap available
> 3: One prompt with 3 answers
> 4: Yes
> 5: Yes
> 6: Yes
> 7: Shouldn't matter, the timer doesn't start until the Omega room is reached

The answers are to `m14-swap.md` 8's questions, with the coordinating session's recommendations: 1 the fade and
facing, 2 the statue after a save, 3 the station's prompt, 4 the wording, 5 a swap before meeting, 6 healing, 7 the
escape timer.

What this fixes:

- **The swap fades** (about 0.45 s), and the incoming hero keeps the outgoing hero's facing.
- **Aria's statue keeps offering Swap after a save**; the player need not leave the room.
- **Fusion's save stations ask one prompt with three answers:** Save / Swap / Cancel. The ship offers Save / Swap /
  Return to castle the same way.
- **The wording:** "Save, or swap characters?" with Save / Swap / Cancel.
- **A swap is allowed before the other hero has been met.**
- **A save room heals whoever stands there**, so at Aria's statue the incoming hero is healed too. Fusion's save
  stations do not heal, as in vanilla.
- **No escape-timer rule is needed for saves:** the timer does not start until the Omega room is reached. The save
  stations work from the orbit change (event 103) on. Meltdown and the power outage stay no-save, as in vanilla
  (**Reading**, lane S's).

## 2026-11-21: no saving between the destruct sequence and the Omega

> We'll need to disable save stations on the ship between the Operations deck destruct sequence and the Omega, since
> the cutscenes will be linked. We'll leave the save rooms in Chaotic Realm on

What this fixes:

- **No saving from the Operations Deck's destruct sequence until the Omega**, because that stretch's cutscenes are
  linked. This replaces "save rooms usable during the escape" (2026-11-21, the goal) for that window.
- **The castle's save rooms stay on throughout the finale**, the Chaotic Realm's three included.
- **Open (asked 2026-11-21):** whether "the ship" here is the gunship alone, or every save station on the station
  during that window. Lane S's reading of the code (INFERRED, being measured) says the countdown starts at the
  Operations Room, not the Omega room; a save made during the countdown would then come back with no timer.

## 2026-11-21: option B; the ship after the Omega is a save with a swap

> MARS has changed it so the countdown starts in the Omega room now, we're keeping that.
>
> We're going to do B, but give the player an option to swap characters when they get in the ship after beating the
> Omega, and treat that moment as a save, so if the player dies to Julius, they don't have to do the whole escape
> sequence again

B was the coordinating session's option: every save station on the station, and the gunship's, off from the destruct
sequence until the Omega.

What this fixes (and closes the previous entry's open question):

- **No save and no swap from the Operations Deck's destruct sequence until the Omega is defeated**, at every save
  station and at the gunship: Fusion's own rule from event 103, kept unpatched.
- **MARS's countdown, which starts in the Omega room, is kept.**
- **Boarding the gunship after the Omega offers a swap and commits a save** (the kernel's commit, as a save station's).
  A death in the castle's finale, Julius's fight included, returns there, or to a later save room, so the escape is
  never replayed.
- **The castle's save rooms stay on throughout the finale**, the Chaotic Realm's three included.

## 2026-11-22: round R1's questions answered; R1 merged

> 1: merge is fine
> 2a: Yes
> 2b: I don't understand this question, clarify
> 2c:I don't understand this question, clarify
> 2d: Yes
> 2e: Station to Castle first
> 3a: Yes
> 3b: Yes
> 3c: Yes
> 4: Yes
> 5: Yes, Yes, yes

The questions were the coordinating session's list after round R1 (lanes X, F, L and S2; `m14-crossings.md` 7,
`m14-foreign-items.md`, `m14-swap.md`).

What this fixes:

- **Round R1 is merged into m1** (lane I's three tested batches).
- **The Forbidden Area's two transitions (02-13, 10-07) stay in the default crossings.** Lane X's Reading is confirmed.
- **With crossings set to `vanilla`,** the worlds meet only at the ship's "To castle" and at Mina's or Arikado's
  "Return to the station?".
- **The default pairing is station-to-castle first** (`cross-first`): as many station-castle links as the castle's
  ends allow, the rest inside Fusion.
- **A Samus item in an enemy drop comes once only.** Aria's own drops keep repeating, as in vanilla.
- **At New, each hero's starting items go into that hero's own record, whoever starts the game.** This also closes the
  gap of Soma having no record before he first reaches the castle. Work for R2.
- **The pickup sound when Soma takes a Samus item stays as built.** **Reading:** "Yes" is read as the sound being
  fine. The lead's playtest can still change it.
- **The charged swing is Soma's own item in the pool.**
- **The ship:** the third answer stays "To castle"; Stay at the castle landing heals the hero (as built); the flight
  after the Omega also shows the station falling. The falling station is work for R2.
- **Still open, asked again in plain words:** 2b, the one-way castle doors (`m14-crossings.md` 5), and 2c, the
  options between no crossings and the default (`m14-crossings.md` 3).

## 2026-11-22: two-way castle crossings, the middle option, every end in "everything"; R2 started

> 2b: Build the fix
> 2ci: The middle option should be sector tubes and main sector elevators
> 2cii: Include them, the tiny passages should be passable if Soma has slide or Giant bat, just as Samus will need
> Morph ball
>
> Yes, start R2 no

and then, as a separate message: "now".

What this fixes:

- **Every castle crossing is two-way.** Each transition room gets ends at its neighbours' doors, so walking through a
  crossing and turning straight back returns the hero to where they were, and both sides of every transition can
  cross (`m14-crossings.md` 5's fix: data records, no code change planned). No one-way castle door is left.
- **The middle crossing option is the sector tubes and the main sector elevators.** **Reading:** only the station's
  numbered tubes and its six main elevators are linked, each to a castle transition, and nothing is linked inside one
  game; the castle's other transitions stay as in Aria. The default also links what is left (the castle's other
  transitions, and anything left on the station) among themselves. To confirm.
- **"Everything" includes every end:** the three one-block passages, the Restricted Lab elevator and the AQA-ARC side
  link. A passage is passable for Soma with his slide (Skeleton Blaze) or the Giant Bat, as it is for Samus with the
  Morph Ball, and the logic asks exactly that.
- **Round R2 starts now** ("no" read as "now", which the lead's next message confirms), run as lanes like R1.

## 2026-11-22: the middle option's links are a random mix

The coordinating session explained that a link can join the station to the castle, the station to itself, or the
castle to itself, and asked whether the middle option should use only the first. The lead:

> All three options should be valid, and the degree to which the Station and the Castle are linked to eachother or
> themselves should be randomized

What this fixes (replacing the Reading of the previous entry):

- **The middle option's links may be any of the three kinds,** and how many of each a seed gets is random. Its doors
  are the sector tubes and the six main elevators on the station, and the castle's transitions on the other side.
  **Reading:** these are the same castle transitions as the default's, the Forbidden Area's two included, so the
  middle option and the default have the same doors. They differ in how the links are paired: the default puts
  station-castle links first (the lead, 2026-11-22, "Station to Castle first"), and the middle option mixes all three
  kinds at random. "Everything" adds the passages, the Restricted Lab elevator and the side link, also mixed at
  random. Every seed still keeps the world connected.

## 2026-11-22: the SO-X ending's seven answers; no swap from the mimic to the Omega

Lane SX's questions (`m14-sox.md`): 1 ability souls usable during the lock, 2 the lock in the castle too, 3 the stun
harmless, 4 the blue core X's resting place, 5 the SO-X whenever Soma is the hero at the Omega, 6 his souls back if
Samus finishes the Omega, 7 how many souls fly. The lead:

> 1: Yes
> 2: Yes
> 3: Correct
> 4: Soma should be able to reach it just fine via the platforms in the middle of the room
> 5: You shouldn't be able to swap characters between the SA-X/SO-X and Omega fights
> 6: See answer to 5
> 7: Mimic chaos intro behavior

What this fixes:

- **Only Soma's red, blue and yellow souls are locked** from the steal until the Omega; his ability souls stay usable.
- **The lock holds in the castle too** (his MP held at 0 there, lane SX's design).
- **The stun does no damage.**
- **The blue core X is reached by the platforms in the middle of the room,** as in Fusion: its resting place is not
  moved. Lane SX measured a resting place left over from an earlier room that a Soma could not reach; that is
  re-measured against the room's own place, and if ours differs from Fusion's, ours is the defect to fix.
- **No swap between the mimic fight and the Omega fight,** in either world (the station's save stations, the ship
  before the Omega, Aria's statues). **Reading:** from the mimic's defeat until the Omega is beaten; saving keeps its
  earlier rules (allowed until the destruct sequence, off from it until the Omega). The ship after the Omega still
  offers the swap. So the hero who fights the mimic is the hero at the Omega: questions 5 and 6 need no rule.
- **The souls leave and return as in Chaos's intro:** 13 souls, red, blue and yellow in turn.

## 2026-11-22: the crossings lane's first three answers

Lane X2's questions (`m14-crossings.md` 8.7): 1 Soma stuck inside a one-block passage without Skeleton Blaze or the
Giant Bat, 2 the hero arriving through a closed wooden door that then opens and closes, 3 the Main Deck to Sector 2
passage's two room versions. The lead:

> 1: Yes, allow him to slide out if he gets stuck like that, but not otherwise
> 2: That's fine
> 3: Correct

What this fixes:

- **Soma may slide out of a one-block passage only when he is stuck in one** (he came out of a crossing inside it
  without Skeleton Blaze or the Giant Bat). Everywhere else a passage still needs one of those souls, in play and in
  the logic.
- **Arriving through a closed wooden door that then opens and closes is kept.**
- **"Everything" links only the version of the Main Deck to Sector 2 passage that MARS loads;** the other version's
  two ends stay unlinked.
- Then, as a separate message, question 4 (in the middle option, the number of station-castle links drawn evenly from
  2 to 24 per seed): "Yes, let's try that to start". **Kept as built, for now;** the lead may change it after playing.
- Still open: lane GF's three questions.

## 2026-11-22: the station-side goal lane's three answers

Lane GF's questions (`m14-goal-station.md`): 1 the message after the last Metroid while Graham lives, 2 the station
closed at the destruct sequence, 3 the flight's ending scene. The lead:

> 1: Yes
> 2: Yes
> 3: Yes

What this fixes:

- **After the last Metroid, while Graham is still alive, the message tells the player to defeat Graham** instead of
  MARS's "Return to Operations Deck."
- **From the destruct sequence every elevator, tube and passage leads back where the hero came from,** so only the Main
  Deck (the way to the Omega) stays open.
- **The flight after the Omega shows Fusion's whole first ending scene,** the station falling (about 10 s).

## 2026-11-22: drops by kind (souls in the soul slot, Samus items in the item slots); Samus breaks station canisters

Lane D's questions (`m14-drops.md` 9): 1 a non-soul item at a drop using the soul's chance, 2 items at the four
bosses' certain soul drops, 3 a station soul canister taken by Samus's touch with no break, 4 "Soma: " on every Aria
pickup box while Samus is the hero, 5 the keycard box "Security Level 2". The lead:

> 1: Souls should only ever use the soul chance. Enemies in Aria have 1 to 2 item drop slots for regular food and
> weapon/armor type drops, those should swap with Samus items like tanks and the soul drop should only ever be Aria
> souls
> 2: Refer to 1
> 3: A breaking animation would be better, as she does with canisters in the castle
> 4: I don't think that's necessary. Every item and pickup is pretty explicitly Samus or Soma's. The only exception I
> can think of is the Samus charge beam vs Soma charged attack. The charged attack box should probably mention about
> how it only works on the station
> 5: That's good

What this fixes (it refines "Enemies can hold any item, use Aria's drop rates always", 2026-11-21):

- **An enemy's soul drop holds only an Aria soul,** at the soul's own chance.
- **An enemy's item drop slots (one or two per enemy: food, weapons, armour) may hold Samus items,** such as tanks, at
  Aria's own item-drop chances. **Reading:** those slots are locations in the generator's pool beside the soul drops;
  Aria's own items may stay in them or move as the fill places them; a Samus item there is taken once (as built).
  Every item the logic needs stays in a canister, never only at a drop (the lead, 2026-11-21).
- **The four bosses' certain drops (Headhunter, Death, Legion, Balore) are soul drops, so they hold only souls.**
- **Samus breaks a soul canister at a station spot with the breaking animation she has for the castle's canisters,**
  not by touch.
- **No "Soma: " prefix on Aria's pickup boxes while Samus is the hero:** every item is plainly one hero's. The one
  exception: **the charged attack's pickup box says that it works only on the station,** so it is not mistaken for
  Samus's Charge Beam.
- **The keycard box "Security Level 2", with no hero's name, is kept.**

## 2026-11-22: twelve answers (drops, the castle's finale, the passage, the mimic room, the ROM scan); R2 batch 1 merged; two SO-X notes

The questions were lanes D's (`m14-drops.md` 9), GA's (`m14-goal-castle.md` 9), X2's (`m14-crossings.md` 8.7, its
fifth), SX's (the mimic room) and P's (`m14-patcher.md` 11, its second), and whether to merge R2's first batch. The
lead:

> 1: All Aria enemies need to have a soul drop. Excess can go in canisters
> 2: Fine for now
> 3: Yes
> 4: That works
> 5: Merge now
> 6: Yes
> 7: Yes
> 8: Yes, for now
> 9: Not sure, it's entered via downward through a vertical transition and has one vertical platform, if that helps
> 10: Leave it for now
> 11: Yes
> 12: Sure
>
> Two notes from the SO-X check.
>
> The second phase monster gets some odd graphics at the top of its head when hit
> Make the Omega Metroid weak to all soul abilities, so that the Mimic using Lightning Doll is consistent

What this fixes:

- **Every Aria enemy's soul drop holds a soul;** the souls left over go to canisters (1). This replaces lane D's
  spread, which left 47 of seed 1's soul drops empty.
- **The filler Potion in canisters stays as built, for now** (2).
- **The station's "Soma: <name>" and "Samus: <name>" prefixes go too** (3), by the same reasoning as the castle's.
- **The castle box "Station: Charged Swing" is kept** (4).
- **R2's first batch (lanes D, P, GF and X2, lane I's bf17a0f) is merged into m1** (5).
- **Graham beaten without the three souls gives Aria's bad ending,** as in Aria and Fuse's randomizer (6).
- **The seal before Julius shows Aria's own dark-smoke barrier** (7), so the player sees why the way holds.
- **Arikado's last line after Graham is kept as written, for now** (8).
- **The room before Julius is still to be confirmed** (9): the lead describes it as entered downward through a vertical
  transition, holding one vertical platform. Lane GA's 05-07 is checked against that description.
- **The Main Deck to Sector 2 passage stays as built for now** (10, option (a)): "everything" links its start version.
- **When Soma starts the mimic fight with neither Malphas nor Hippogryph, the blue core X rests low enough to reach
  from the floor; otherwise it rests at Fusion's own place** (11).
- **The release check's ROM scan may skip a table computed from a formula and a window made only of RAM, I/O and video
  addresses,** each listed in the bundle; the page's release check uses the same rules (12).
- **The SO-X fight's second phase (the monster) shows wrong graphics at the top of its head when hit:** a defect to fix.
- **The Omega Metroid is hurt by all of Soma's soul abilities,** so the SO-X's Lightning Doll attack on it is
  consistent.

## 2026-11-22: three answers (batch 2 merged), the playtest notes of R2's seed, and "swap anywhere"

The questions: lane D's two choices (the second copies at soul drops never a needed soul nor the enemy's own; the
castle's "Samus: " prefix dropped too) and whether to merge R2's second batch. The lead:

> 1: Yes
> 2: Yes
> 3: Yes

Then the lead's playtest notes:

> * I saved as Samus in the post creaking skull save, and the graphics broke. I then saved again with the broken
>   graphics and it crashed
> * When a castle door leads to a sector elevator heading up, the player starts on the elevator pad phasing into the
>   top of the elevator station. The player arrives fine but the elevator cutscene is all messed up
> * Soma should not have slide on the station by default, and air slide should be linked to it
> * Soma shouldn't have a starting red soul anymore, since red souls act as missiles now. Make sure missile blocks are
>   weak to all red souls, I was unable to break a missile block with Giant Skeleton
> * There are wrong pickup graphics on the station. Morph ball looked like a missile tank, speed booster looked like a
>   pb tank. Use the sprites from MARS for those pickups
> * There was a pb tank pickup in corridor with no text label
> * There was also a pb tank that looked like a missile tank
> * The game crashed when I killed an Arc demon in the top galamoth room with Screw Attack
> * I'm still having a bit of lag as Samus in the castle especially as Samus in the big rooms
> * Does Soma get experience from Samus's kills?
> * I think we should do away with the "Swap at save rooms" mechanic and replace with "swap anywhere." There's a lot
>   of potential for annoying backtracking when one character has the logical ability but the player needs to switch
> * Make Aria bosses immune to Screw Attack, except for the first 4 mob enemies (Creaking Skull, Manticore, Great
>   Armor, Big Golem).
> * I saved as Soma in the final save in the corridor and graphics broke
> * Add Fuse's Aria soul compass. Having one for Fusion would be nice too
> * I entered a door in Fusion, then turned around instantly as the hatch was closing again and I got stuck in the
>   hatch and softlocked
> * Tried to screw attack the spinning disc in the manticore room and crashed the game

What this fixes:

- **The second copies at soul drops are never a needed soul and never the enemy's own; the castle's "Samus: " prefix
  stays dropped** (1, 2).
- **R2's second batch (lanes GA, SX, D's drops by kind, P's follow-ups; lane I's aaa808d) is merged into m1** (3).
- **Defects to fix:**
  - a save at a castle statue breaking the graphics, as Samus (after Creaking Skull; a second save then crashed) and
    as Soma (the Castle Corridor's last save room);
  - a castle crossing into a sector elevator going up: the hero starts on the pad inside the top of the elevator
    station, and the elevator's scene is wrong;
  - wrong pictures at station pickups (the Morph Ball as a Missile Tank, the Speed Booster as a Power Bomb Tank, a
    Power Bomb Tank as a Missile Tank) and a Power Bomb Tank with no message in the Castle Corridor;
  - crashes with Samus's Screw Attack in the castle: killing an Arc Demon in the upper Galamoth room, and hitting the
    spinning disc in the Manticore's room;
  - Samus's lag in the castle's big rooms;
  - a hero stuck in a Fusion hatch after turning back through a door as it closed (a softlock).
- **Soma has no slide on the station unless he owns it** (Skeleton Blaze), and his slide in the air goes with it.
- **Soma starts with no red soul** (red souls are his missiles), and **every red soul breaks missile blocks** (Giant
  Skeleton's did not).
- **The station's pickups use MARS's own pictures** for its items.
- **Aria's bosses are immune to the Screw Attack, except Creaking Skull, Manticore, Great Armor and Big Golem.**
- **Fuse's soul compass for Aria is added; one for Fusion is wanted too.**
- **The swap: "swap anywhere" replaces "swap at save rooms"** as the lead's direction (the swap rule is seed data:
  CLAUDE.md, architecture 4.3). **Open:** how the player asks for a swap outside a save room, whether the windows
  without a swap stay (from the mimic fight to the Omega), and whether "save rooms only" stays as a setting.
- **Experience** (the lead's question): Samus's kills in the castle run Aria's own kill path, so their experience
  goes to Soma's level (VERIFIED by reading: `m14-foreign-items.md` 9, `00-lead-directives.md` "No levels for Samus").

## 2026-11-22: swap anywhere, from the pause menu

Asked how the player asks for a swap outside a save room ((a) a held button combination, (b) an entry in the pause
menu), the lead:

> Pause menu entry

What this fixes:

- **A swap is asked for from the pause menu, anywhere,** in both worlds and as either hero: the menu each hero opens
  in each world gets a "Swap" entry. It works through the swap's existing in-place re-entry.
- **Readings, until the lead answers the rest of the question:** a swap is still refused from the mimic fight to the
  Omega (the lead, 2026-11-22), and also during boss fights and scenes, since the re-entry would restart a fight;
  "save rooms only" stays as a setting, with "anywhere" the default swap rule.

## 2026-11-22: the swap's refusals and setting; the seed played; the compass in both worlds

The questions: whether a swap is also refused during boss fights and scenes, whether "save rooms only" stays as a
setting, whether the lead played seed 1 (AOF1-Q3qLN...), and what a compass on the station points to. The lead:

> Yes
> Yes
> Yes
> Everything the Fuse compass points to, in addition to:
>
> Missile Launcher, Super Missiles, Ice Missiles, Diffusion Missiles, Charge Beam, Soma Charge, Wide Beam, Plasma Beam,
> Wave Beam, Ice Beam, Varia Suit, Gravity Suit, High Jump/Jumpball, Morph Ball, Space Jump, Speed Booster, Screw
> Attack, Bombs, Power Bombs

(The list was one item a line.)

What this fixes:

- **No swap during boss fights and scenes,** besides the window from the mimic fight to the Omega (the previous
  entry's Reading, now confirmed).
- **"Save rooms only" stays as a swap setting;** "anywhere" is the default.
- **The lead's playtest notes of this day were from seed 1, AOF1-Q3qLNtSprtVRMjewNFKKBQA** (image 00b57066).
- **The compass counts, in both worlds, what Fuse's counts plus the listed items.** Fuse's "Soul Compass" (`majctr`)
  shows a number next to the HP bar: how many soul canisters and books remain in the current area (VERIFIED by reading
  `<diamondsoul>/docs/re/fuse-settings.md`, which paraphrases Fuse's own option text). **Reading:** ours shows the
  number of locations left in the current area (a castle area, a station sector) that hold a soul in a canister, a
  book, or one of the listed items (the Missile Launcher to the Power Bombs, and Soma's charged attack), next to each
  hero's HP in each world; it is a setting, on by default.
- **R2's third batch waits for the lead's word on merging** (the question was asked again).

## 2026-11-22: eight answers on the playtest batch; the playtest batch merged

The questions: the compass's areas (the Underground Cemetery counted with the Reservoir) and its icon, lane SW's two
Readings (a Fusion ambush counts as a fight; no swap in Chaos's room), the Buer hop in the randomizer, the Winged
Skeleton, which red souls the logic counts as missiles, the hatch softlock's room and hero, the bosses' immunity to
Samus's other contact attacks and their touch while she screws, and whether to merge the playtest batch. The lead:

> 1: Split the Cemetery
> 2: Match Fuse
> 3: Correct
> 4: Yes
> 5: Yes
> 6: Yes, logically, but all souls should break em
> 7: Between a save and navigation room I think sector 2, Soma
> 8: Yes, Yes
>
> Merge now

What this fixes:

- **The compass counts the Underground Cemetery as its own area,** apart from the Underground Reservoir (1).
- **The compass's number has no icon, as Fuse's** (2).
- **A Fusion ambush (locked hatches) counts as a fight, and Chaos's room is refused for a swap** (3).
- **The Buer hop stays in the randomizer** (4).
- **The Winged Skeleton goes into the pool as one more red soul** (5).
- **In play every red soul breaks missile blocks; the logic counts as missiles only the red souls that reach a block
  from every side** (6).
- **The hatch softlock was Soma's, at a hatch between a save room and a navigation room, the lead thinks in Sector 2**
  (7), to be reproduced there.
- **Aria's bosses (the same ones as for the Screw Attack) are also immune to the charged spin, the shinespark and the
  Speed Booster, and a boss's touch hurts Samus while she screws** (8).
- **The playtest batch (lanes PA, PB, PC, SW, CP; lane I's f144b9c) is merged into m1.**

## 2026-11-23: the hatch's direction; batch 5 merged; the web page asked about

> From the navigation room into the save room, then turned around in the save room and got stuck. Fairly early in the
> seed.
>
> Which 9 souls did you define as "Every side"?
>
> Merge it now, how far out are we from having the useable randomizer page?

What this fixes:

- **The hatch softlock:** Soma went from a navigation room into a save room, turned around inside the save room as the
  hatch closed and was stuck; early in seed 1 (AOF1-Q3qLN...). Lane PB reproduces it in that direction, on the seed's
  own image and early state, at every sector's navigation-to-save door.
- **R2's batch 5 (lane I's 52cf65e: lanes PA's, PB's and CP's follow-ups to the eight answers) is merged into m1.**
- The lead's two questions are answered in the coordinating session's report (the nine souls; the page's distance).

## 2026-11-23: fewer missile souls in the logic; Mandragora and Bomber Armor as power bombs; R3 started lean

> Lets remove Ghost, Needles, and Cockatrice from the "is missiles" pool. I don't think they will be reliable enough.
> Also, Mandragora and Bomber Armor, as "power bombs" shouldn't break missile blocks, only reveal them.
>
> Start with the lean work for now

What this fixes:

- **The logic counts as missiles only Bat, Tiny Devil, Disc Armor, Slime and Giant Skeleton.** Ghost, Needles and
  Cockatrice leave that set (not reliable enough), and Mandragora leaves it too, by the next rule. **Reading:** these
  souls still break missile blocks in play; only the logic stops relying on them.
- **Mandragora and Bomber Armor are Soma's power bombs: they reveal missile blocks but do not break them.** Every other
  red soul with a hit still breaks missile blocks in play.
- **Round R3 (the web page) starts lean:** two lanes, the page (W1) and Python in the browser (W2); the checks (W3)
  and the release (W4) after the weekly usage reset of 2026-11-25. Pyodide's release files and its Node package are
  downloaded now, pinned and recorded in `THIRD-PARTY.md`, as approved on 2026-11-21.

## 2026-11-23: batch 6 merged; a dev version before publishing; the page's address; the hatch once more

> Merge M6 now, I'll do some playtests after generating from the page myself.
>
> 2: Do you have a dev version for me to look at before publishing publicly.
>
> It should work offline ideally, but not a huge priority
>
> AriaofFusion.pages.dev
>
> Expert settings under more options is good
>
> 3: Elaborate on this question
>
> 4: No, I literally just walked through the right facing door from a Nav room to a save room, and then turned
> around as soon as I entered the save room, and got stuck

What this fixes:

- **R2's batch 6 (lane I's fd41437: the missile rule, the page, its browser builder) is merged into m1.** The lead
  will playtest seeds generated from the page.
- **A dev version comes before the public one:** the lead looks at it first.
- **Offline use is wanted but not a priority** (W4, if cheap).
- **The page's address is AriaofFusion.pages.dev** (Cloudflare Pages). **Reading:** this answers where the licence
  page points for the source; the source is offered from the same site (an archive of the release's commit), which
  the GPL allows. To confirm.
- **Expert settings stay under "More options".**
- **The ROM-scan question is to be explained again** (the lead asked).
- **The hatch:** Soma walked right through a navigation room's right-hand door into a save room and turned around as
  soon as he was in it. Not reproduced in 186 tries by lane PB (`m15-playtest-station.md` 3.3); left open until it
  happens again with a save state from just before.

## 2026-11-23: the page's section on each hero's equivalent abilities

> The site needs an instruction section that explains the equivalent abilities for each character:
>
> Soma in the Station:
>
> * Soma gains a ledge-grab ability when on the station, as the station geometry is heavily built towards
>   ledge-grabbing, and Soma's jump is lower than Samus's.
> * All red souls break missile blocks. Red souls will also be required to damage Core-X
> * High strength red souls break Super Missile Gerons (list all red souls that apply)
> * Cockatrice and Catoblepas serve as Ice Missiles/Beam and freeze enemies as ice does
> * Soma has his own charged weapon attack that is findable as a progression item. It damages everything that normal
>   Fusion charge beam can and is required for the Mega-Core-X
> * Any red soul that phases through walls can serve as Wave Beam and open wave gates
> * Buer breaks bomb blocks, and the player will also hop into the air when using Buer while crouching (equivalent to
>   a morph ball bomb bounce)
> * Slide allows Morph Ball checks, and the player will be able to press A in front of one tile gaps to air slide in
>   (equivalent to a midair morph)
> * Black Panther is the Speed Booster Equivalent. It requires no charge, so it only destroys Rippers, no one shot
>   kills to any other enemies
> * Mandragora and Bomber Armor serve as Power Bombs, and function exactly as power bombs do on the station
> * Giant Ghost is the Screw Attack equivalent. It grants the same invulnerability and instant kills as Screw Attack
>   does (only on the station), and breaks all blocks that Screw Attack does
> * The Logic will always give the player Dive Kick before BOX or XBOX is required. Dive kick kills both bosses in 10
>   hits, as BOX was really annoying to fight as Soma otherwise
> * Skula gives the player Gravity Suit movement and allows for the use of Black Panther and Giant Bat while
>   underwater
> * Undine allows Soma to walk on water in the station, but is not known to be needed for any checks at this point.
>
> Samus in the Castle:
>
> * Ice Beam, Ice missiles, and Diffusion Missiles freeze enemies and allow standing on them, just as in Fusion
> * Screw Attack does not do damage to Headhunter, Death, Legion, Balore, Graham, Julius, or Chaos
> * Samus can speed boost and shinespark as in Fusion, and stairs and ledges have been modified to maintain the
>   boost. Samus will also run on top of the surface of water when speedboosting.
> * Both Gravity Suit and Speed Booster are required to get through the Waterfall, you must shinespark or speed boost
>   through with Gravity Suit equipped
>
> If I forgot any other important changes, please include them

What this fixes:

- **The page gets a section on each hero's equivalent abilities in the other world,** from the lead's list, with the
  other important changes added (the swap, the one item pool, the goal and the finale's rules, the compass, the
  drops). **Reading:** every line is checked against the game as built (code, logic, checks) before it goes on the
  page; where the lead's line and the build differ, the difference goes back to the lead rather than onto the page
  (for example the list of bosses immune to the Screw Attack, which as built is set by enemy id, and the red-soul
  rules decided on 2026-11-23: in play Mandragora and Bomber Armor reveal missile blocks without breaking them).

## 2026-11-23: playtest notes from a seed of the page; the page's instructions

> Playtest notes:
>
> * The Sector 2 right tunnel to Arena exit in the test seed had 3 Aria hallway transition rooms in a row
> * Arc Demon causes a crash when killed with Screw Attack
> * Many Screw Attack multi hit kills in the castle causing crashes
> * Soul drops should always be souls, including bosses. I got a potion from Headhunter
> * I got a Muramasa drop from Lubicant. Is that unrandomizezd or a coincidence?
> * Merman dropped a missile tank in the water, which sank to the bottom, and moved with Samus when she moved
> * Can we add an option for the JonataGuitar Recolor to be added? (With credit)
>
> Webpage and Instructions notes:
>
> * Need to include info about how Galamoth grants temperature resistance in the castle, and Gravity Suit contributes
>   to lava/acid resistance
> * Add Accordions on page for all setting segments besides "Preset"
> * Get rid of the option to choose which character you can start as at new, it should always be one
> * The guide feels like it's missing red souls, why isn't Skeleton mentioned for example?
> * Add a note about Catoblepas working in midair
> * Add a note to the slide bit about how the air slide replaces the midair morph requirement
> * Include a full list of enemies one-shot by Killer Mantle
> * Remove any specific mention of the "mimic" or "SO-X". Just call it the SA-X. I want it to be a surprise for the
>   players

What this fixes:

- **Defects:** the castle's Screw Attack crashes are not gone (an Arc Demon killed by it; many multi-hit kills); a
  boss's soul drop gave a Potion (Headhunter); a Merman's Missile Tank drop sank in water and then moved with Samus.
- **Every soul drop is a soul, bosses' included** (as decided on 2026-11-22; Headhunter's broke it).
- **A question to answer from the seed:** whether Lubicant's Muramasa was the seed's placement or Aria's own drop.
- **The crossings:** no run of Aria transition hallways in a row (three were linked one after another from Sector 2's
  right tube toward the Arena). **Reading:** a link may not lead from a castle transition room straight into another
  one.
- **One starting hero:** the new/continue screen no longer offers a choice of hero at New. **Reading:** the seed's
  settings name the starting hero (Samus, Soma or random), and New starts as that one; the lead to confirm the
  default.
- **The page:**
  - accordions for every settings group except the preset;
  - all the red souls that break missile blocks in play listed, Skeleton's among them, apart from the five the logic
    counts;
  - Catoblepas works in midair;
  - the air slide stands in for the midair morph;
  - the full list of enemies Killer Mantle kills at once;
  - how Galamoth gives Samus temperature resistance in the castle and the Gravity Suit lava and acid resistance, once
    checked against the build;
  - no mention of the mimic or the SO-X: it is called the SA-X, so that it stays a surprise.
- **JonataGuitar's recolour as an option, with credit:** wanted; the file, its source and its permission are to be
  named by the lead before anything is downloaded.

## 2026-11-23: the starting hero stays the player's choice in the game; the recolour; two yeses

> 1: The game itself should give an option to start as either, but the rando page doesn't need to give a choice to
> change that option
> 2: Get it from the Diamondsoul workspace, it has it there, there's permission to share yes
> Yes, yes

What this fixes (and corrects the previous entry's Reading on the starting hero):

- **The game keeps its choice of hero at New** (either hero, on the image's own new/continue screen, as built). **The
  page has no setting for the starting hero:** it builds seeds that allow either start, as now.
- **JonataGuitar's recolour is "Symphony of the Colors" v1.0,** a palette mod for Aria of Sorrow (USA), kept in the
  lead's diamondsoul workspace as a BPS patch (`<diamondsoul>/vendor/palettes/symphony-of-the-colors-v1.0.bps`,
  141,702 bytes; it changes palette data only, 69,801 colours; its readme credits JonataGuitar as the artist)
  (VERIFIED by reading `<diamondsoul>/docs/PALETTES.md`). **Permission to share it: yes** (the lead, relaying
  JonataGuitar's permission, as diamondsoul's `vendor/PERMISSIONS.json` records for its own site). It becomes an
  option of the randomizer, credited to JonataGuitar on the page, in THIRD-PARTY.md and in the spoiler; its file is
  copied under `third_party/` after a scan against both ROMs, not relicensed. Masked Dedede's newer version is not
  part of this (the lead named JonataGuitar's).
- **The nine differences of the two heroes page keep the build as it is,** and **the release check reports matches in
  Pyodide's pinned files without refusing them, refusing only on our own files.**

## 2026-11-23: Soma's heat and lava as the game does; drop-only items in the pool; batch 7 merged; credits

> Match the game
>
> Items that are given only as drops should still exist in the item pool like any other
>
> Shuffle Aria's drops in
>
> I don't have the direct save or seed from that bug, I'll let you know if it is reproduced in future testing.
>
> Merge batch 7 with these fixes.
>
> Add a credits section on the bottom for MARS/Randovania, Fusecv, JonataGuitar, and a disclaimer that this project
> was made with coding assistance from Claude Opus 5.5, but is heavily human tested.

What this fixes:

- **The logic asks of Soma on the station what the game asks:** Galamoth for heat (Fusion's Varia Suit), Galamoth
  with Skula for lava (and acid as the game measures it), Skula for moving under water (Fusion's Gravity Suit there).
- **Items that Aria gives only as enemy drops (Muramasa and the rest) are in the item pool like any other item,** and
  **Aria's own enemy drops are shuffled in:** no item slot is left to roll Aria's own item.
- **The Screw Attack crash stays open** until the lead reproduces it with a save or a seed.
- **R2's batch 7 (lane I's 28e4b0c) is merged into m1.** **Reading:** "with these fixes" also approves merging the
  fixes of this entry as batch 8 once its suite is green.
- **The page ends with a credits section:** the MARS Team and Randovania, fusecv, JonataGuitar, and the statement
  that the project was made with coding assistance from Claude Opus 5.5 and is heavily tested by people.
- **JonataGuitar's recolour (Symphony of the Colors v1.0) is built now,** as the credit names it (the lead's earlier
  entry; it was held for the weekly reset).

## 2026-11-23: "Read before playing"

> Also, make the "The two heroes" link say "Read before playing" and make it bigger and more prominent

What this fixes:

- **The page's link to the two heroes page reads "Read before playing"** and is a large, prominent call-out a player
  sees before building (lane W1, batch 8).

## 2026-11-23: JonataGuitar's recolour re-encoded

Lane P found 44 literal 32-byte windows of JonataGuitar's BPS file equal to Aria's own bytes (`m14-patcher.md` 13), so
the file cannot be committed under the no-ROM-bytes rule. Asked whether to ship an equivalent patch of our own
encoding (every run equal to the ROM a copy from the player's own ROM; the same target, byte for byte) or the original
with a named exemption, the lead:

> Yes, re-encode it

What this fixes:

- **The recolour ships as our own re-encoding of JonataGuitar's patch:** the same colours and the same resulting image
  (its target CRC32), with no byte of either ROM in the file; the credit says it is re-encoded from JonataGuitar's
  v1.0. The no-ROM-bytes rule keeps no exemption for game data.
- **Reading:** with the option on, Soma's colours on the station follow it too (his station palette is read from
  Aria's), as in the castle; the lead to say if not.

## 2026-11-23: the Top Floor's wrecking ball, a Sector 2 canister, Hippogryph for vertical speed blocks, the page's wording, castle canisters that look like their item

> Samus wave beam should allow breaking the top floor dead end wrecking ball from behind, ensure the logic accounts
> for this.
>
> The far left check in sector 2 has a broken canister graphic when playing as Samus
>
> Hippogrpyh should be logically required for vertical speed booster blocks and this should reflect in the
> instructions
>
> Remove the note about Soma's souls being disabled after the SAX (it will be obvious, and this spoils the surprise)
>
> Change the phrasing "and heavily test by people" to "and human tested"
>
> Also, the vanilla canisters in the castle shouldn't always look like canisters. They should outwardly reflect
> whatever item they've become.

What this fixes:

- **Samus's Wave Beam breaks the Top Floor's dead-end wrecking ball from behind, and the logic counts it.**
- **A defect:** the far-left location of Sector 2 shows a broken canister picture when Samus is the hero.
- **Soma's Speed Booster blocks struck from below (vertical) need Hippogryph in the logic,** and the page says so.
- **The page no longer mentions Soma's souls being taken after the SA-X** (it will be obvious in play, and the note
  spoils it).
- **The credit line reads "Made with coding assistance from Claude Opus 5.5, and human tested."**
- **The castle's canisters show the item they hold,** not always a canister.
- **Order, by the weekly usage (91%, reset 2026-11-25 22:00):** the page's wording and the two logic changes now; the
  Sector 2 picture and the castle canisters' look after the reset.

## 2026-11-23: batch 9 merged

> Merge now

What this fixes:

- **R2's batch 9 (lane I's 4db13c8: Hippogryph for Speed Booster blocks struck from below, the page's wording) is
  merged into m1.** No game code changed in it.
- **The wrecking ball:** as built, Samus's Wave Beam cannot break the Top Floor's dead-end wrecking ball from behind
  (the ball takes a hit only within 80 px of the hero, Aria's rule; behind the wall she stands 84 px away; lane D,
  `m14-drops.md` 0). The game change comes first, after the weekly reset, and only then the logic.

## 2026-11-23: the held work started now

> Do it now, there's enough usage

What this fixes:

- **Everything held for the weekly reset starts now:** the Sector 2 canister picture for Samus and the castle's
  canisters showing their item (lane D), the wrecking ball's reach for her Wave Beam and then its logic (lane PA), no
  chain of castle transition rooms in the crossings (lane X2), R3's W3 checks and W4 release build (lane W2), and the
  page's offline use (lane W1). Publishing stays the lead's step.

## 2026-11-23: no difficulty settings for now

The coordinating session explained how seeds' difficulty is set today: each source's default (Randovania's default
Fusion preset, every trick at 0, damage strictness 1.5 counted per edge against full energy; Fuse's default Aria
logic, checked completable on 40 of Fuse's own seeds), no trick ever asked of a hero in the other world, and that
hero's damage not counted except Soma's heat, cold, Ice-X and lava; and asked whether to add difficulty settings. The
lead:

> Not now

What this fixes:

- **No difficulty or trick settings for now;** the defaults stay until playtests show what is too easy or too hard.

## 2026-11-23: a serious swap bug; Skula shown as a Missile Tank

> Serious bug: If I pause when actively walking, and then use the swap feature, the character continues moving during
> the loading animation, phasing through walls and breaking the game. Also I had an issue where Skula appeared as a
> missile tank

What this fixes:

- **Defect (serious):** a swap chosen from the pause menu while the hero was walking lets the hero keep moving during
  the fade, through walls. The hero must stand still from the choice until the incoming hero is in place (lane SW,
  every menu, both worlds).
- **Defect:** a soul (Skula) shown with a Missile Tank's picture. A soul looks like a soul wherever it sits (lane D,
  with the canister pictures).

## 2026-11-23: CLAUDE.md's MARS line brought in line

Lane W2 committed MARS's patcher and base patch under `third_party/mars/` for the release (each scanned against both
ROMs, credited), as the lead's 2026-11-21 decision allows; one line of CLAUDE.md still said the base patch is never
committed. Asked whether to update it, the lead:

> Yes, update it

What this fixes:

- **CLAUDE.md's Fusion-bases rule now says the base patch comes from the local file or the committed copy under
  `third_party/mars/`, scanned and credited.** The no-ROM-bytes rule is unchanged.

## 2026-11-24: playtest notes (Metroid colour, compass, Creaking Skull, swap door, faster swap, swap by L+R, Giant Ghost)

> * Found an infant metroid in the castle, it looked kinda pink instead of green, is that intentional?
> * Samus picked up a green key and the soul compass didn't decrease
> * Creaking Skull's head is still shootable after death
> * Include info in the "please read" about how to switch off Samus's abilities in the castle
> * I swapped characters next to an open boss door in the castle, when I finished the swap, the door had closed, and
>   wouldn't open
> * Make the station swap faster, that whole save room loading jingle is too long
> * Add a feature to swap characters by holding the two triggers
> * Giant Ghost shouldn't work underwater in the station without Skula

What this fixes:

- **Defects:** an Infant Metroid in the castle drawn pink (it should be green); Creaking Skull's head still shot after
  its death; a swap next to an open boss door in the castle leaves the door closed for good.
- **The compass counts keycards too** (a Samus keycard taken in the castle did not lower it). **Reading:** keycards
  and Infant Metroids join the compass's items, and every castle canister counts whatever it holds, as Fuse counts
  canisters.
- **The page explains how Samus switches her abilities off in the castle.**
- **The station swap is faster:** no save room's loading jingle.
- **A swap can also be asked by holding both triggers (L and R),** besides the pause menu, with the same refusals.
- **Giant Ghost does not work under water on the station without Skula,** in play and in the logic.

## 2026-11-24: batch 10 merged; recharge rooms and Aria's save rooms heal both heroes

> Merge now
>
> Recharge rooms and Aria save rooms should heal both Soma and Samus

What this fixes:

- **R2's batch 10 (lane I's 4e61f67: the hallway rule, offline use, the wrecking ball, the swap's still start, the
  castle canisters showing their item, the release build with MARS's files) is merged into m1.** Release candidate
  49a8 is built from it.
- **Fusion's recharge rooms and Aria's save rooms heal both heroes,** the one standing there and the other, whose
  state is kept in the kernel's hero record. This replaces "a save room heals whoever stands there" (2026-11-21).
  **Reading:** healing is each hero's own (Samus's energy, and in a recharge room her missiles and power bombs as
  Fusion refills them; Soma's HP and MP); Fusion's save stations still do not heal, as in vanilla.

## 2026-11-24: pad swaps skip the jingle; go on regardless of usage

Lane SW measured that a swap from the station's pause menu already skips the save-loading jingle (31 frames), while
a swap at a save pad keeps Fusion's loading pose and jingle (the ship needs that pose). Asked whether pad swaps should
skip it too, the lead:

> Yes, skip it, disregard the usage limit

What this fixes:

- **A swap at a station save pad skips the save-loading jingle and its wait,** as the menu's does; the ship keeps
  Fusion's own pose, which it needs.
- **The remaining work goes on without waiting for the weekly reset:** swapping by L+R, both heroes healed at
  recharge rooms and Aria's save rooms, then the next batch. (If the weekly limit is reached, work stops until it
  resets; nothing can be done about that.)

## 2026-11-24: batch 11 merged

> Merge now

What this fixes:

- **R2's batch 11 (lane I's 59bfc10: pad swaps without the jingle, both heroes healed, swapping by L+R, Giant Ghost
  under water, the green Infant Metroid, the compass counting keycards, Metroids and the castle's canisters, Creaking
  Skull's bones, the page's ability toggles) is merged into m1.** Release candidate 7139 is built from it.

## 2026-11-24: the page's links fixed; batch 12 merged

The lead reported that none of the dev site's links worked (an error page on every click). Cause, found by lane W1:
Cloudflare Pages redirects `x.html` to `x`, and the first service worker cached those redirected answers and served
them to page loads, which Chromium-based browsers refuse; Firefox accepts them, so the local checks passed. Fixed in
service worker v2 (pages network-first, nothing redirected stored or served, the old cache replaced), with a
Pages-like server and a link walk added to `make web-firefox`. Release 7139 was rebuilt in place (the same pack). The
lead:

> Merge now

What this fixes:

- **R2's batch 12 (lane I's dd138fc: service worker v2, the release rule allowing a page-only rebuild of a folder) is
  merged into m1.**

## 2026-11-24: the dev site works

> Good to go now, thank you

What this fixes:

- **Release 7139 with service worker v2 works on the lead's Cloudflare Pages dev deployment** (the links included),
  as the lead reports. Publishing it at AriaofFusion.pages.dev stays the lead's step.

## 2026-11-24: Soma's jump height on the station (a logic gap)

The coordinating session explained the spoiler of seed AOF1-ZseLN... (swap anywhere: both heroes counted as available;
the early game on Soma's souls). The lead:

> Ok but Soma can't reach Arachnus as he can't jump high enough to make it through the first half of his room

What this fixes:

- **A logic defect:** Fusion's database assumes Samus's base jump, so a height it asks nothing for is counted free for
  Soma too. Every station edge whose height Soma's base jump and ledge grab cannot climb must ask him for his height
  (Malphas, Hippogryph or the Giant Bat, as the room needs); Arachnus's approach first (lane PB).

> And Samus can't defeat him

- **A second logic defect, the same seed:** with sphere 0's kit (no Missile Launcher; its spot holds a Missile Tank)
  Samus cannot defeat Arachnus, yet the logic opens his arena's pickup at sphere 1. Lane PB checks what the logic asks
  for Arachnus, measures what the game needs, and audits every Fusion boss's requirement against Randovania's.

> I can confirm that missile tanks without missile launcher, and pb tanks without power bombs, do not let you fire the
> weapon

- **In the game, tanks only add capacity:** firing missiles needs the Missile Launcher (Missiles), firing power bombs
  needs Power Bombs (the lead, confirmed in play). The logic must ask exactly that; no requirement may be met by a
  tank alone (lane PB checks the converted logic and the fill).

## 2026-11-26: playtest notes (spikes, weapon priority, souls while crouched, Core-X grab, money bags, compass, warps, swap and room state)

> * In the lower clock tower, post Skula check, the downward facing spikes on the ceiling do no damage to Samus
> * Raise the priority of Samus's weapons in the pool, particularly beams. Soma is getting weapons way faster.
> * Make Bomber Armor cost 50MP
> * Samus got stuck on the stairs in the Garden room containing a Golem
> * Several Core-X become grabbable at a point slightly too high in the air for Soma to reach without any height
>   upgrades. Make the grab point a little lower
> * There are a few checks in the castle that typically have money-bags but should be part of the rando item check
>   pool. Compare to standard Fuse rando settings to see these checks
> * In the Stormy Towers section of Quarters, there's a few broken graphics in the background sky
> * Bomber Armor needs to be useable while crouched, and I still couldn't deploy Mandragora while crouched either
> * Major item checks count against the compass even when they've been replaced with minor checks. Ensure that the
>   compass only goes down when progression items or soul canisters are picked up
> * I froze a Wooden Golem and it had a clipdata that was way too tall
> * Add an option to warp to the start of the castle from inside the castle (equivalent to the ability to warp to
>   start as Samus in the station
> * Add an option for Soma in the Station to warp to start without swapping to Samus first
> * Swapping characters refreshes the room state, which respawns enemies and breakable blocks. The enemies isn't a huge
>   issue.

What this fixes (lanes: PA the castle and Samus, PB Soma on the station, D the pool and the compass, SW the menus and
the swap):

- **Defects, castle (PA):** the Lower Clock Tower's ceiling spikes after the Skula check do not hurt Samus; Samus
  stuck on the stairs of the Floating Garden's Golem room; broken background sky in Inner Quarters' stormy towers; a
  frozen Wooden Golem's platform far too tall.
- **Soma on the station (PB):** Bomber Armor costs 50 MP; Bomber Armor and Mandragora can be used while crouched;
  every Core-X's grab point a little lower, so Soma reaches it without height.
- **The pool and the compass (D):** Samus's weapons, beams above all, placed earlier (a fill priority); the castle's
  money-bag spots that Fuse's standard settings count as checks join the pool; the compass counts only progression
  items and soul canisters, by what a spot holds, not what it held in vanilla.
- **Menus (SW):** "warp to start" in the castle, as Samus has on the station; Soma on the station can warp to start
  without swapping; **a swap keeps the room's broken blocks** (respawned enemies are acceptable).
- **Batch 13 (the height logic) is re-run:** lane I stopped on an expired sign-in before its suite.

## 2026-11-26: more playtest notes (broken blocks after a swap, the books, Chaos, Soma on the station, weights, the ship's drop-off)

> * The enemies aren't a huge issue, but the breakable blocks are. If the player stands where a breakable block was and
>   then swaps characters, that character will swap and clip inside the new blocks, causing clipping out of bounds and
>   all sorts of weird stuff that we want to avoid
> * I had one seed where the book text was fully vanilla, but the spoiler log indicated they had been randomized
> * I had the same momentum bug occur when I warped to start
> * There was a broken charged swing canister pre-Mega X E-tank check in sector 6
> * Ridley let me go after grabbing me (Soma) and I zipped through the wall and out of bounds
> * MIssiles don't seem to do damage to Graham phase 3
> * The Mimic Soma needs way more health and a bit less strength
> * The Chaos phase 1 statues didn't properly take Samus's abilities like we discussed
> * Remove the missile drain effect of the yellow statue. Just disable missile use while the statue lives. Samus can't
>   regain missiles during the fight to it's unfair to take them all in phase 1
> * Chaos mini-orbs were really hard to hit when shooting with a fully upgraded beam
> * Cemetery should count as an area and be shuffled
> * Add info about the compass to the how to play section
> * Add info about how to go between the station and the castle with mina and the ship (in the how to play section)
> * Charge Core boss had a broken graphic
> * I had a lot of trouble flying Soma as bat through 1-tile gaps in the Station and would waste lots of MP.
> * When Soma is hit in water in the station, he falls really slowly and doesn't regain movement until he hits the
>   ground. Match his "taking damage in the water on the station" to Samus behavior instead
> * Make Yakuza weak to fire (I assume Nettori already is, but if not, them too) All bosses should have the same
>   weakness as the rest of their sector enemies
> * Give Malphas and Buer/Bombs higher weight than Hippogryph/Bat and Mandragora/Bomber Armor/Power Bombs. It can be
>   frustrating trying to get to bomb checks with only PBs, and Soma's movement without malphas is really tough. Don't
>   make it an impossibliitiy , but make it less common.
>
> * Finally, see what your options are for having Samus's ship literally drop the player off in the Garden room
>   pre-Julius. Also look to see if it's possible to place Hammer there with his shop and custom dialogue.

Then: "Get to work on all of these notes, and restart batch 13 run and get that all going".

What this fixes (with the first notes of the day, all go into batch 14; batch 13 is re-run first):

- **A swap keeps the room's broken blocks (SW), and this is the important half.** Today a swap rebuilds the room, so
  blocks the player broke come back, and the hero who arrives can stand inside them and clip out of bounds. After a
  swap, blocks broken before it stay broken, in both worlds; enemies may come back. **Reading:** if a block cannot be
  kept broken in some case, the swap must still never put the hero inside solid ground.
- **Warp to start (SW):** the momentum bug (the hero keeps walking through the fade) also happens on a warp to start,
  and is to be fixed there too. **Reading:** the castle's warp to start is a pause-menu entry beside SWAP, for either
  hero in the castle, and goes to the castle's first room; Soma's warp on the station goes where Samus's goes.
- **The castle's goal and Chaos (GA):** one seed showed vanilla book text while its spoiler log listed randomized
  text; missiles do not hurt Graham's third phase; Chaos's first-phase statues did not lock Samus's abilities as
  decided on 2026-11-18 (red her charge, blue Screw Attack and Space Jump, yellow her missiles); **the yellow statue
  drains no missiles, it only stops her firing them while it lives**; the small orbs are hard to hit with a fully
  upgraded beam.
- **The SO-X ending and the station's bosses (SX):** the Mimic Soma gets far more health and a little less strength;
  every station boss has the weakness of its sector's enemies (Yakuza weak to fire; Nettori checked); Ridley's grab
  must not release Soma into a wall.
- **Soma on the station (PB):** flying as the bat through one-tile gaps costs too much MP and is hard; hit in water,
  he falls slowly and has no control until he lands: he is to react as Samus does.
- **Pictures (PC):** the Charged Swing canister before Sector 6's Mega-X Energy Tank check is drawn broken; the Charge
  Core-X has a broken graphic.
- **Weights (D):** Malphas, and Buer and Bombs, come earlier than Hippogryph and Giant Bat, and than Mandragora,
  Bomber Armor and Power Bombs. A weight, not a rule: no seed is barred.
- **The Cemetery is an area of its own in the shuffle (X2)**, as it already is for the compass (2026-11-23).
- **The page's How to play (W1):** a part on the compass, and a part on travelling between the station and the castle
  (Mina, the ship); also the new warps once built.
- **A study, nothing built yet (X2):** can Samus's ship set the player down in the Floating Garden's room before
  Julius, and can Hammer stand there with his shop and new lines? Options and costs go to the lead first.

## 2026-11-26: the warps' and the broken blocks' Readings confirmed

Asked whether the three Readings of the entry above were right (the castle's warp to start a pause-menu entry beside
SWAP, for either hero, to the castle's first room; Soma's warp on the station going where Samus's goes; a block that
cannot be kept broken must at least never leave the hero inside solid ground after a swap), the lead answered:

> All correct

What this fixes: the three are decisions, no longer Readings. SW builds them as stated; W1 writes the page's How to
play from them.

## 2026-11-26: where the money bags were

Told that all 18 of vanilla Aria's money-bag spots are already checks in our pool, the lead named the spots where a
money bag still showed:

> The three I recall are:
>
> The far hallway at the top of Arena (behind a Final Guard)
> The top of the Eastern Reservoir boat pushing room, behind what I think was an Arc Demon?
> The long dead-end hallway in Dance Hall, behind the Creaking Skull, but a few rooms down all the way at the very end

What this fixes: lane D checks these three spots in the game itself, not only in the seed's tables: what the room
draws and gives, against what the spoiler log says is there. **Reading:** a money bag at a spot the spoiler log fills
means the patcher does not reach that spot, as with the books; if the spots are not in the pool at all, they join it.

## 2026-11-26: the ship's landing before Julius

Given lane X2's study (`m14-ship-garden-study.md`: the flight after the Omega already sets the player down in 05-07,
the Floating Garden room before Julius, behind a fade; option S1 a ship that lands, lowers the hero and leaves; S2 a
ship drawn standing), the lead answered:

> The ship comes down, lands, lowers the hero, and then remains there as a Save/recharge room, functioning the same way
> it did on the Station

What this fixes:

- **The landing is seen:** the ship comes down into 05-07, lands, and lowers the hero (either hero; both can arrive
  there).
- **It stays, and works as it does on the station:** touching it refills the hero and offers the ship's save and swap,
  as in the docking bay. **Reading:** no flight is offered there, since the station is gone by then (it fell onto
  SR388); both heroes are refilled, as recharge rooms and statues do since 2026-11-24.
- Hammer in 05-07 and the Charged Swing canister's break were asked in the same message and are not yet answered.

## 2026-11-26: batch 13 merged

Asked whether to merge batch 13 (lane I, tested 82f67c1: Soma's height logic; 461 unit tests, 463 of 463 emulator
checks, 406 guards, web-equal and web-firefox; release 265e), the lead answered:

> Merge now

What this fixes: m1 has batch 13 (aee3dea). Checked on m1 by the coordinating session: `make test-unit` 461 OK (one
expected failure); samus-mode 7e940a39, demo 8d38176c, demo-mars ec7eabfc, the same as lane I's; `make rando SEED=1`
gives AOF1-sKyLNtSprtVRMjIzTVWKBQA, image 91bedc0a, lane I's (VERIFIED, run on m1).

## 2026-11-26: which orbs

Told that lane GA had made the small orbs of Chaos's first phase hittable (the red statue's shots, which no beam could
hit), the lead answered:

> That's all good, but I was talking about the small blue homing orbs on Chaos phase 2

What this fixes: the note "Chaos mini-orbs were really hard to hit when shooting with a fully upgraded beam" is about
**the small blue homing orbs of Chaos's second phase**. GA's first-phase fix stays; GA now measures and fixes the
second phase's orbs against her beams, plain and fully upgraded.

## 2026-11-26: what a warp to start keeps

Asked whether a warp to start should keep everything gained since the last save (a teleport, nothing saved) or go back
to the last save as a death does, and whether Samus's warp on the station should match, the lead answered:

> Warp to start loses anything not done since the last save

What this fixes:

- **Every warp to start goes back to the last save, as a death does**, then sets the hero down at the start of the
  world they warped from: the castle's warp at its first room (00-00), the station's at MARS's starting location.
  Nothing is saved by a warp. A file never saved starts over as New.
- **Samus's own warp on the station matches.** Today it puts the station back only to her last arrival (a crossing, a
  swap or a save); it now goes back to the last save, like the new two.
- **Reading:** the hero who warps stays the hero (Soma warps without swapping, as asked on 2026-11-26), not the hero
  who made the save; the warps are refused only where the menus are (scenes, transitions), since a restore is clean
  wherever a death is.

## 2026-11-26: the station warp's load animation

Asked whether, after a warp to start on the station, Fusion's "loading a save" animation (213 frames, about 3.5 s,
as MARS's own warp plays it) before the hero moves is acceptable, the lead answered:

> That's fine

What this fixes: the animation stays as built (SW, 526ab29). Also recorded from SW's batch: in the castle a swap keeps
the 16 breakable walls Aria's save flags carry; while one of 05-14's two flagless walls is broken, SWAP is refused in
that room (the decision of 2026-11-26: never leave the hero inside solid ground).

## 2026-11-26: the Arena candle ships unchecked; the lead checks it in play

Told that the three candle spots are converted in the image (lane D, b4eae1e), two of them seen holding the seed's
item in play, while the Arena's (08-06) could not be reached by the check (the camera stays on the room's first screen
after a room request), the lead answered:

> You can ship it with the assumed fix and I'll confirm in playtest

What this fixes: batch 14 takes lane D's candles as they are; the Arena spot is the lead's to confirm in play. Letting
every item (Samus's, keycards, Metroids, the Charged Swing) stand at the three candles goes to the next batch.

## 2026-11-26: batch 14 merged; Hammer, the swing's break, the bosses, the bat

Asked whether to merge batch 14 (lane I2, tested 5e5133d: 475 unit tests, 487 of 487 emulator checks, 406 guards,
web-equal and web-firefox; release c6e1) and the open questions, the lead answered:

> Merge now
>
> Answers:
>
> Yes, with his normal endgame shop option
> Yes
> Good for now, I'll check. Yes, yes, yes, yes
> Sector 2 behind the power bomb block in the big main upper room
> Normal Bomber Armor cost in the castle
> Logic should count bat, but enlarging the passages or shrinking the bat in those cases would help
> I'll let you know if I see these again

What this fixes (the answers in the order asked):

- **Batch 14 is in m1** (e8ab143). Checked on m1 by the coordinating session: `make test-unit` 475 OK (one expected
  failure); samus-mode a9e6cbd4, demo 6d9fd387, demo-mars 86395053, the same as lane I2's; `make rando SEED=1` gives
  AOF1-XV2LNtSprtVRSjZLNVSKBQA, image 9d41bddf, lane I2's (VERIFIED, run on m1).
- **Hammer stands in 05-07, the room before Julius, with his shop as it is at the end of the game** (X2's option H1,
  his own lines). **Reading:** his stock is the endgame pool whatever the story flags say when the player gets there.
- **Taking the Charged Swing's canister breaks it open**, as a soul canister breaks, with no soul flying out.
- **The Mimic Soma's numbers stand for now** (14 of his swings of health, 3/4 of his strength); the lead checks them in
  play.
- **Yakuza stays weak to fire** (it is fought in the Main Deck, whose enemies are Sword), **and its fire hit effect is
  drawn** (it needs OBJ tiles of its own in its room).
- **Bosses' resistances follow their sector too** (Nettori loses its Ice resistance, Ridley its Fire, Nightmare resists
  Ice instead of Dark, B.O.X. resists Fire, B.O.X. 2 Dark), as their weaknesses do since batch 14.
- **The Core-X bosses stay neutral; the SA-X and the Omega stay Ice.**
- **Mandragora failed while crouched in Sector 2, behind the Power Bomb block in the big main upper room.** To
  reproduce there.
- **Bomber Armor keeps Aria's own cost in the castle** (80 MP); 50 on the station.
- **The logic counts the Giant Bat for one-block passages**, besides the slide; and those passages are made easier for
  the bat, by enlarging them or shrinking the bat there. **Reading:** shrinking the bat's body in one-block passages
  is preferred, since it needs no room edit.
- **The unreproduced reports** (the Golem-room stairs, the Wooden Golem's platform, the ceiling spikes' exact spot)
  wait for the lead to see them again.

## 2026-11-26: soul canisters' break everywhere; Yakuza's Dark; Hammer's lines are the lead's

Asked whether soul canisters should also break open in the station rooms with no free sprite slot (as the Charged
Swing's now does, borrowing the message box's slots), and whether Yakuza should lose its Dark resistance (Main Deck
enemies resist nothing), the lead answered, and added a wish:

> Yes, and yes.
>
> I want to write hammer's dialogue in the Garden myself

What this fixes:

- **Soul canisters break open in every station room**, the rooms with no free sprite slot too, with the same borrowed
  slots as the swing's break.
- **Yakuza resists nothing** (as built in batch 15 by SX).
- **Hammer's lines in 05-07 are the lead's own text.** The project builds the means: in 05-07 only, his lines come
  from a text file of ours that the lead writes (elsewhere he keeps Aria's lines), with a guide to the box's limits.
  Until the lead's text arrives, a placeholder stands. **Reading:** the text is the same in every image (not per
  seed), and his shop stays as decided (the endgame stock).

## 2026-11-26: Hammer's line in the Garden

The lead wrote Hammer's dialogue for 05-07:

> "Hey there! That's a fancy ship ya got there, no wonder you're so popular with the ladies!"

Then, a moment later:

> change you're to "yer"

What this fixes: his text in 05-07 (lane HD's text file), in place of the placeholder, for either hero, is
"Hey there! That's a fancy ship ya got there, no wonder yer so popular with the ladies!" It is split into boxes
and lines at natural breaks within the box's limits; the lead's wording is kept exactly.

## 2026-11-26: the bat out of MP in a passage

Asked whether it is acceptable that Soma, flying as the Giant Bat through a long one-block passage on the station, can
run out of MP inside it, change back crouched, and must wait for his MP to come back before flying on (the logic counts
no MP), or whether the logic should ask for enough MP or Skeleton Blaze for long passages, the lead answered:

> Waiting is fine

What this fixes: the logic stays as PB built it in batch 15 (edb2c68): the Giant Bat passes one-block passages, with
Skula under liquid; no MP is counted.

## 2026-11-26: Hammer's line, punctuation

Shown Hammer's two boxes in 05-07, the lead answered:

> Looks good, but add a period at the end of the first box and  capitilize "No"

What this fixes: his text in 05-07 is two boxes, "Hey there! / That's a fancy ship / ya got there." and "No wonder
yer so popular / with the ladies!" (the comma after "there" becomes a period; "no" becomes "No").

## 2026-11-26: batch 15 merged

Asked whether to merge batch 15 (lane I2, tested 403fae6: Hammer in 05-07 with the lead's line and the endgame
shop, the canisters' breaks, the bosses' resistances and Yakuza's fire effect, Mandragora at the lead's spot, the bat in
one-block passages; 492 unit tests, 499 of 499 emulator checks, 407 guards, web-equal and web-firefox; release 344b),
the lead answered:

> Merge now

What this fixes: m1 has batch 15 (aae94f4). Checked on m1 by the coordinating session: `make test-unit` 492 OK (one
expected failure); samus-mode f803642b, demo 7c6f724a, demo-mars 0ab643ee, the same as lane I2's; `make rando SEED=1`
gives AOF1-q82LNtSprtVRMjYxSVKKBQA, image 71b5d76f, lane I2's (VERIFIED, run on m1).

## 2026-11-27: playtest notes on release 344b (heals, pictures, the compass, swaps, the areas, the Mimic, a vampire Metroid, the ship, Hammer)

With the spoiler log of the seed played (`AOF1-zKqLNrEwtDQwNjI3NzO0NDE1NNapVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRMjYxSVKKBQA`):

> * Any heal, like a save or Orb in the castle or a recharge room or Core-X in the station should heal both characters
>   back to full
> * There was a bad cansiter graphic in the following rooms: Arachnus arena, Under lava in Sector 1, above lava in
>   Sector 3 bottom right corner
> * The yellow keycard in Zazabi speedway appeared red
> * The Metroid in Crumble City top had wrong colors
> * I lost my soul compass in Stormy Towers
> * Samus item descriptions shouid match vanilla when Soma picks them up
> * Major bug: I swapped characters mid elevator ride and got stuck, so forbid that
> * Softlock bug: Missile block guarding min--fridge re-formed when I went to exit. Ensure blocks that are supposed to
>   stay broken do so
> * Samus still has a decent amount of lag in the castle. The Graham fight was especially noticable
> * I felt like I cleared everything but never found Dance Hall, Chapel, Cemetery, or the Forbidden entrance? Were
>   those looped and inaccessible? All areas should be reachable in every seed
> * Mimic Soma stays frozen for too long when hit with freeze by the player. It's easy to stunlock him. Make his freeze
>   really short like it is for the SA-X and prevent the cheese win
> * When the Mimic Core X steals Soma's souls, we hear the "good" sound effect of Soma gaining a soul. Replace that
>   with like a grunt or some negative sound
> * Have the SO-X Core-X give the player Lightning Doll if they don't have it already, for consistency
> * Change the spoiler log to have more comprehensible area names. It's tough to read as is
>
> * New idea: Always replace the vanilla Black Panther canister behind Graham with an "Evil vampire baby metroid" So if
>   the player chooses 5 metroids to win, 5 will be scattered as usual, but they will need 5 + the 1 vampire metroid
>   behind Graham to win. Change the colors of this Metroid to look like a little vampire
>
> * Can you make the ship full size and park it up higher so that it matches the docking bay? Also can you have the
>   tractor beam underneath function for the save/swap function just as it did in the docking bay?
> * As for Hammer, his dialogue needs to immobilize the player during. I was able to pause during dialogue and it
>   really messed up the screen
> * Make sure there's an option to save progress at the Hammer Ship
> * The bottom of the ship graphic also looks a bit messed up, almost like a bad reflection

What this fixes (all go into batch 16, each lane fresh from m1 7be2e9d):

- **Every heal heals both heroes to full (lane K).** A castle save statue, a boss's orb (Aria's `Create_BossOrb`
  0x080D6F18), a station recharge room and absorbing a Core-X refill the hero in play and the other hero's record.
  This widens 2026-11-24 ("recharge rooms and Aria's save rooms heal both heroes"). **Reading:** "Orb" is the orb a
  castle boss leaves; "full" is each hero's own as on 2026-11-24 (Samus's energy, missiles and power bombs; Soma's HP
  and MP); Fusion's save stations still do not heal, as in vanilla; the Mimic's and SO-X's Core-X count as Core-X.
- **No swap during an elevator ride (lane K),** a refused window like 05-14's broken wall; the logic's swap windows
  (`W.swap_ok`) learn it.
- **A block that stays broken in vanilla stays broken (lane K):** the missile block on the way out of Sector 5's
  Mini-Fridge (room 14, Randovania's name) came back and shut the lead in. **Reading:** the cause is to be found
  (our swap-block keeping of 2026-11-26 is the first suspect); the fix covers every block of that kind, not this one.
- **Samus's speed in the castle (lane F):** she still lags there, worst in Graham's fight.
- **Every location is reachable in every seed (lane R).** VERIFIED (the coordinating session, the generator's own
  sweep with the seed's placement, from each start): the lead's seed leaves 27 locations and 18 drops unreachable even
  with everything: 12 in the Chapel, 9 in the Dance Hall, 4 in the Cemetery, 2 in the Forbidden Area. The generator
  today requires only that the seed is beatable. **Reading:** a link table that cuts off any location, from either
  start, is rolled again; enemy drops count as locations.
- **The spoiler log in plain names (lane R):** areas by the games' own names (the castle's as Aria names them, the
  station's sectors as Fusion names them), and crossing ends by area, room and side instead of `aria/bound-00-27-left`.
- **Pictures on the station (lane G):** the canister in Arachnus's arena, under the lava in Sector 1 and above the
  lava in Sector 3's bottom right corner; the yellow keycard in Zazabi Speedway drawn red; the Metroid at the top of
  Crumble City in the wrong colours.
- **The castle's compass and the items' text (lane C):** the soul compass disappeared in the Stormy Towers; a
  Samus item Soma takes shows its vanilla Fusion description. **Reading:** the text is the message
  vanilla Fusion shows for that item, in either world.
- **The Mimic and the SO-X (lane M):** the Mimic Soma's freeze is very short, as the SA-X's is, so he cannot be
  stun-locked; when the Mimic's Core-X takes Soma's souls the sound is a hurt or negative one, not the soul-gained
  sound; the SO-X's Core-X gives Lightning Doll if Soma does not have it.
- **The vampire Metroid (lane V), new:** the location behind Graham where vanilla has Black Panther (`TopFloor - Boss
  Black Panther`) always holds an extra Infant Metroid, drawn in vampire colours. Go mode needs the chosen number of
  scattered Metroids plus this one (5 chosen: 5 scattered and the vampire one, 6 in all). Black Panther goes into the
  pool like any other soul. **Reading:** the HUD's and the messages' Metroid count show the total (6); the colours are
  the lane's proposal, shown to the lead before release. The case of 0 Metroids chosen is asked.
- **The ship in 05-07 (lane S):** full size, parked high as in the docking bay, its tractor beam underneath doing the
  save and the swap as there; the save is offered there as on the station; the bottom of its picture is fixed.
  Hammer's lines hold the player still, and START does not open the pause menu while he speaks. **Reading:** if the
  full-size ship does not fit the room's sprite budget, the lane reports the options before building.

## 2026-11-27: a Samus item's message in the castle

Told by lane C that Aria's item box has one line (about 113 px) while every vanilla Fusion item message has two (and
seven use Fusion's button glyphs), and offered (1) a two-line box in Aria's dialogue style, the game held until A,
(2) two item boxes one after the other, or (3) the castle as it is, the lead answered:

> Two-line dialogue box

What this fixes: when Soma takes a Samus item in the castle, its vanilla Fusion message shows in a two-line box in the
style of Aria's dialogue (the statue question's box), and the game waits for A. On the station Soma already gets the
vanilla message (lane C, bbfb528). **Reading:** a button glyph Aria's font lacks is drawn from Fusion's own glyph or
written as the button's name, the lane's choice, shown to the lead. Whether Samus's own castle takes use the same box
is asked.

## 2026-11-27: Samus's own castle takes use the same box

Asked whether Samus, taking one of her own items in the castle (where today she too sees only the item's name in
Aria's one-line box), should get the same two-line box with the vanilla Fusion message, the lead answered:

> Yes, same box

What this fixes: in the castle, every Samus item shows its vanilla Fusion message in the two-line box, whichever hero
takes it (lane C switches `AOF_FMSG_SAMUS` on). Keycards, the Metroids and the Charged Swing keep their own boxes.

## 2026-11-27: the Mimic's freeze lockout

Told by lane M that the Mimic's freeze is already as long as the SA-X's (80 frames, measured on both), that the
stun-lock comes from every freezing hit renewing it (as Ice Missiles renew the SA-X's in vanilla, which has no window
after a thaw), and offered A (once a freeze begins he cannot be frozen again or have it renewed for 200 frames; his
freezing attacks still hurt him) or B (his freezing attacks freeze him but take no health, which does not stop the
lock), the lead answered:

> A: 200-frame lockout

What this fixes: when a freeze begins on the Mimic Soma, no freeze can start or be renewed on him for 200 frames (the
80 frozen, then about 2 s free); hits in that time still hurt him. Lane M builds it with the byte granted for it
(struct Mh +0xF, IWRAM 0x03006C4F).

## 2026-11-27: the vampire Metroid with 0 Metroids chosen

Asked whether, with 0 Metroids chosen, the vampire Metroid behind Graham is still needed, the lead answered:

> Yes, still needed

What this fixes: the Reading of "playtest notes on release 344b" is confirmed. The vampire Metroid is always there
and always needed: with N Metroids chosen go mode needs N + 1, and with 0 chosen it needs the vampire Metroid alone.

## 2026-11-27: the full-size ship stays behind the lintel and the pillar

Shown lane S's full-size ship parked high in 05-07 (Fusion's own 18 parts, its top at the top of the screen, the
room's lintel over the top of the dome and the pillar over the right wingtip, at OBJ priority 2), beside Fusion's
docking bay, and asked whether to keep it behind them or draw it in front, the lead answered:

> Keep it behind

What this fixes: the ship stays as built, behind the lintel and the pillar. Not answered, and standing as Readings
until the lead says otherwise: the landing's own question is "Save, or swap characters?" with Save and Swap only (the
landing is a checkpoint), while the beam's question later adds Cancel, as the docking bay's does.

## 2026-11-27: station canisters under a ceiling stay whole

Shown lane G's pictures of Sector 3's tank spot above the lava (Sova Processing: the canister whole, 16 x 32, nearly
all of it behind the block above; lane G found that this, not the halved-picture fault, was the "bad canister graphic"
there), a mock of the canister halved into its 16 x 16 block, and Bob's Abode's spot, and asked whether the 31 tank
spots with a block right above should show the half-height canister, keep it whole, or draw it in front of the wall,
the lead answered:

> Keep it whole

What this fixes: 2026-11-19's "Keep it whole" stands at every spot, under a ceiling too. Lane G's 9f20b68 is as built;
nothing changes for the 31 spots.

## 2026-11-27: Samus's remaining lag in the castle is accepted

Told by lane F that Samus's lag in Graham's fight fell from 117 to 51 lag frames of 900 (8ca9cb5: her swap narrowed,
an empty-slot scan skipped; Soma, in our image and in vanilla, lags nowhere), that where Aria's own pass is already
heavy (Graham, 00-06, 03-19, 03-06, 07-14) her remaining cost still pushes some passes over, and offered faster
cartridge wait states in the castle (WAITCNT 0x401B; Graham's phase 2 from 48 lag frames to 5, flashcart support
unknown), drawing less of her shots, drawing her shots straight into Aria's sprite list (a study), or accepting the
rest, the lead answered:

> Accept the rest

What this fixes: lane F's gains are kept and nothing more is built for her speed now. The wait states stay as they
are (no change to WAITCNT). `samus-lag-mars-demo` holds the gain (at most 70 lag frames of 900 in Graham's fight).

## 2026-11-27: the vampire Metroid's colours

Shown lane V's three versions of the vampire Metroid beside an ordinary one (1 today's dark purple, from the lane's own
choice of a dark crimson inner ring; 2 a white shell, pale grey-white inner ring and dark crimson inside in Samus's
existing OBJ row 2, where the red eyes come out purple; 3 the same in exact colours with red eyes, which needs an OBJ
palette row of its own in 09-00), and the pickup after a real walk past Graham, the lead answered:

> 3: pale, red eyes

What this fixes: the vampire Metroid is drawn pale (white shell, pale grey-white inner ring, dark crimson inside) with
red eyes, in exact colours, from an OBJ palette row of its own in 09-00 (row 13, granted in R2-ram.md) while it stands
there untaken. Lane V's real walk (4378ecf) stands: beaten Graham, the jump to 09-04's left door, Aria's "Vampire
Metroid" box and the count, for both heroes.

## 2026-11-27: playtest notes on batch 16 (the endgame save): the groan, Soma held in the SO-X scene, Hammer

Playing the endgame save on seed 1's release a6df image (lane I3's, from the SO-X fight to the ending), the lead
wrote:

> * Soma's groan during the soul-steal is better, but can you make it so the full groan plays at the end of the soul
>   steal? It kinda stutters currently
> * Can you make it so Soma can change the direction he's facing from crouched right to crouched left - during the
>   SO-X cutscene when he's immobilized. in the Samus equivalent, she can look up and down, so this would be similar.
> * Soma can still move and do inputs during Hammer's custom dialogue. This still totally messes up on screen graphics
>   if you pause and unpause during this. Soma needs to be locked and uncontrollable during this dialogue interaction

What this fixes (batch 16 is not merged; these go onto its integration branch first):

- **The steal's groan plays once, whole, at the end of the steal (lane M).** Today each of the 13 souls' arrivals
  restarts Soma's hurt voice about 8 frames apart, which stutters. **Reading:** the arrivals play no voice; the full
  groan plays once when the last soul has gone.
- **Held in the SO-X scene, Soma can turn (lane M):** while he is immobilized in the scene, LEFT and RIGHT turn him
  between crouched facing right and crouched facing left, as Samus can look up and down in hers. Nothing else moves
  him.
- **Hammer's lines lock Soma (lane S).** Lane S could not reproduce this on its images; the lead sees it on the
  endgame save's path (the flight, the landing in 05-07, then Hammer as Soma). Soma must not move or act, and START
  must not pause, from the first box of Hammer's lines to the last. **Reading:** the same for Samus.

## 2026-11-27: batch 16 merged

Asked whether to merge batch 16 (lane I3, tested 114ed4e, record 71f1832: every location reachable in every seed and
the spoiler in plain names; heals for both heroes; no swap during an elevator ride; never-reform blocks kept; the
Mimic's groan, turning, freeze lockout and Lightning Doll; the station's pictures; the compass in the sky rooms; the
castle's two-line item box with the world held; Samus's speed in the castle; the full-size ship with its tractor beam;
Hammer's hold with Julius's door open; the vampire Metroid; 503 unit tests, 516 of 516 emulator checks, 408 guards,
web-equal and web-firefox; release c519, the endgame save and the vampire saves on seed 1), the lead answered:

> Merge now

What this fixes: m1 has batch 16 (3c46725). Checked on m1 by the coordinating session: `make test-unit` 503 OK (one
expected failure); samus-mode cd4eba08, demo f56435a8, demo-mars 571013e7, the same as lane I3's; `make rando SEED=1`
gives AOF1-qM6LNtSprtVRSjY1tFSKBQA, image fd2e93f2, lane I3's (VERIFIED, run on m1).

## 2026-11-27: batch 17: the groan both ways, Hammer's music, the speed check's margin

Asked whether to look at `samus-speed-mars-demo` passing at its budget (84 of 84) now or in the next batch, the lead
answered:

> Add it to the next batch along with:
>
> * I liked the stuttering grunt during the soul steal, just leave the full grunt at the end
>
> * The Garden Hammer works now, but my first time talking to him killed the garden music and didn't start the Hammer
>   music, the second time talking to him did work though.

What this fixes (batch 17, from m1 51f1e9f):

- **The steal's groan both ways (lane M):** each soul's arrival plays Soma's hurt voice again, as before c0cd183
  (the stutter the lead liked), and the full groan still plays once at the end, after the last arrival, whole.
- **Hammer's music in 05-07 (lane H):** the first talk with Hammer stopped the Floating Garden's music and did not
  start Hammer's; the second talk did. The first talk must behave as the second (and as vanilla Hammer's does in
  00-00): his music starts, and the room's music comes back as vanilla's does after him.
- **The speed check's margin (lane SP):** `samus-speed-mars-demo` passes with no margin. Find why the maximum reached
  the budget and make the check sound: either her cost goes down, or the budget is shown to be the wrong yardstick and
  is grounded again on a measurement; not raised to make it pass.

## 2026-11-27: batch 17 merged

Asked whether to merge batch 17 (lane I4, tested ebfa4e3, record f0f19d8: the steal's grunt at each arrival and the
full grunt at its end; Hammer's music in 05-07, the Garden's music back after his shop and his song started over
Samus's louder sounds; `samus-speed-mars-demo` judging mean (at most 78) and max (at most 87); 503 unit tests, 519 of
519 emulator checks, 408 guards, web-equal and web-firefox; release 765c, the endgame and vampire saves on seed 1),
the lead answered:

> Merge now

What this fixes: m1 has batch 17 (49ca742). Checked on m1 by the coordinating session: `make test-unit` 503 OK (one
expected failure); samus-mode dc14c88a, demo 8eb325df, demo-mars 31cf4217, the same as lane I4's; `make rando SEED=1`
gives AOF1-MOWLNtSprtVRMjczTVaKBQA, image 2f971461, lane I4's (VERIFIED, run on m1).

## 2026-11-28: a public source repository

> Help me create a public Git repo to host the source code for this project

Asked where, how the history goes public, whether the third-party files are covered and what to do with the short
quotes of Aria's item text in the documents (found by the coordinating session: every one of m1's 1,329 commits is
authored and committed as "Jason-Opus-stuff" with a personal e-mail address; a scan of every file version in m1's
history against both ROMs, by the patcher's rules, found two old versions of `m8-soma-pickups.md` quoting the Sherman
Ring's text, and no absolute path or e-mail address in any file), the lead answered:

> GitHub, new organisation
>
> Full history, address replaced
>
> Yes, all covered
>
> Keep the short quotes

What this fixes:

- **The repository is on GitHub, under a new organisation** the lead creates; the lead creates the empty public
  repository there.
- **The full history is published with the author and committer address replaced** by a no-reply address. The
  rewrite is made on a copy; this checkout and its history stay as they are. Commit hashes differ in the public copy.
- **`third_party/` is published as it is,** with the credits in `THIRD-PARTY.md`: the lead confirms that fusecv's
  relink list and Aria logic, and JonataGuitar's palette, are covered for a public source repository.
- **Short quotes of game text in the documents and tests stay.** The no-ROM-bytes rule still holds for everything else.
- **Reading:** only m1 (`m1/crossing-prototype`) is published, as the public `main`; the lanes' branches stay local.
  The push is made only on the lead's go, once the repository exists.

## 2026-11-28: bug desk batch 1 merged

Asked whether to merge bug desk batch 1 (branch `claude/eager-goldstine-109392`, tested f507eb0, record 9fc7ca4: a
beta tester's "extremely muffled audio when returning to the BSL from the castle", until a hard reset; the cause was
the two sound FIFOs' sample latches left out of step by the castle, which routes FIFO A only, so Fusion's mono mix
through both FIFOs played as a comb filter; the hand-over now runs both latches empty, step 3a in
`src/kernel/handover.s`; new check `fifo-latch` with its mutation run; finale.py's "weapon given" settled as the
script's expectation; 503 unit tests, 520 of 520 emulator checks, 408 guards, web-equal and web-firefox; release bb32),
the lead answered:

> Merge now

What this fixes: m1 has bug desk batch 1 (faa1b6c). Checked on m1 by the bug desk: `make test-unit` 503 OK (one
expected failure); samus-mode 01858431, demo 3144cfa8, demo-mars 86755b80, the same as the branch's; `make rando
SEED=1` gives AOF1-ngeLNtSprtVRSkoyNlKKBQA, image 5d09faf0, release bb32's (VERIFIED, run on m1). Seed codes from
release 765c do not build on bb32 (the data version changed with the hand-over code).

## 2026-11-28: the source link on the web page

The public repository was pushed (https://github.com/Yemapparatus/Aria-of-Fusion, `main`, 1,331 commits with the
lead's GitHub no-reply address, every tree the same as m1's; GitHub reads the licence as GPL-3.0). Asked whether to
link it from the randomizer's web page, the lead answered:

> Yes, add the link

What this fixes:

- **Every page's footer links the public repository as "Source code"** (`index.html`, `heroes.html`, `about.html`),
  and the licence section of `about.html` gives its address. A release still carries its own `source.zip`, which
  `about.html` links as the release's exact source.
- **Reading:** the link appears online with the next release the lead uploads; the public repository is updated from
  m1 (`tools/public_repo.py build`, then `push`) only on the lead's go.
