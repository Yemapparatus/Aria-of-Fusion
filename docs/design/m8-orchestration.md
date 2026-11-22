# M8 orchestration: Opus 5.5 lanes on what remains of the Soma mode (2026-11-17)

The lead asked for it (`00-lead-directives.md`, 2026-11-17, evening): the placement table is approved with two moves,
Opus 5.5 agents work the remaining items, and when the Fable allowance is used up the session goes on with Opus 5.5 on
this plan. The 90 % usage stop is lifted. This page is the plan of record for that work. The state of each lane is in
the lane's notes file, in the notes folder named in every agent's brief (outside the repository).

## 1. Round 1: three lanes at once, then one integration

| Lane | Where | Pieces, in order | Document |
|---|---|---|---|
| E, engine | the main checkout, branch `m1/crossing-prototype` | E1 ladders; E2 the Giant Bat (flight); E3 Black Panther, then Flying Armor; E4 water (Skula, Undine), then Galamoth's hazards | `m8-soma-mode.md`, next sections |
| P, pickups | worktree `.claude/worktrees/soma-pickups`, branch `soma/pickups` | P1 the generator with the lead's two moves, the seed, the build option, the tank spots; P2 the ability spots (data pads, Core-X) | `m8-soma-pickups.md` |
| B, bosses and pads | worktree `.claude/worktrees/soma-bosses`, branch `soma/bosses` | B1 the story's first steps as Soma (navigation pads, Adam, the data room) and Arachnus; B2 the Charge Core-X and Zazabi | `m8-soma-bosses.md` |
| I, integration | the main checkout, once lane E has finished | the two branches merged (`git merge --no-ff`), the suite, the playtest image | the notes folder |

Why this cut: the first slice the lead plays (`m8-soma-mode.md` 8: the Main Deck and Sectors 1 and 2 as far as Zazabi)
needs the pickups, the three bosses, ladders and, with the lead's move, the Giant Bat. The lanes are cut so that their
files hardly meet. Each piece is one fresh agent, which reads its lane's notes first.

## 2. Who may write what

- **Lane E:** `src/soma/soma.c`, `combat.c`, `soma_gfx.c`, `life.c`, `numbers.h`, `sound.c`; its own new checks
  (`tools/emu_checks/soma_<piece>.py`) and the `soma-mode` check; `m8-soma-mode.md`, `m3-heroes.md` section 6, and the
  check counts in `CLAUDE.md` and `tools/README.md`.
- **Lane P:** `tools/soma_pickups.py`, `seeds/soma-pickups.json`, `tools/build_combined.py`, the `Makefile`, a new
  `src/soma/pickups.c`, `src/fusion/` where a hook is needed, its own checks and spikes, `m8-soma-pickups.md`. In
  `src/soma/hero.c`, `menu.c` and `life.c` only small hooks, marked with a comment naming the lane.
- **Lane B:** a new `src/soma/boss.c`, its own checks (`soma-boss-*`, `soma-pads`) and spikes
  (`tools/spikes/soma-bosses/`), `m8-soma-bosses.md`. In lane E's files only small marked hooks.
- **Everyone:** `src/soma/symbols.txt` and `patches.json`: append one block at the end under a comment naming the lane
  (the merge keeps every block). Lanes P and B do not touch `m8-soma-mode.md`, `m3-heroes.md`, `CLAUDE.md`,
  `tools/README.md` or `docs/README.md`: they list in their notes what the integration must add there.

## 3. Reserved, so that nothing is claimed twice

Read `m3-heroes.md` section 6 before taking anything. IWRAM reserved per lane (ASSUMED free on the unit's standing
evidence; search `src/` for the range and put a canary on it once before relying on it): lane E 0x030061E0-0x030061FF
and 0x03006380-0x030063FF; lane P 0x03006400-0x0300647F; lane B 0x03006480-0x030064FF. OBJ tiles: lane E has the rest
of Samus's beam rows (0x88-0x9F, 0xA8-0xBF), to be measured free while he plays; OBJ palette row 2 is the thrown
soul's and Buer's. Anything else (EWRAM, patch sites, tiles, palette rows): measure it free, then write it in the
lane's notes; lane E also adds its rows to `m3-heroes.md`.

## 4. Rules for every piece

As `CLAUDE.md` has them, and as sections 20 to 26 of `m8-soma-mode.md` show: measure the vanilla game first (Aria's
code in `ref/cvaos` and a spike in the castle like `tools/spikes/soma-mode/buer.py`; Fusion's in `ref/mf`); build; an
emulator check with a mutation that fails it, run and recorded; the whole suite green; a section in the lane's
document with VERIFIED, INFERRED and ASSUMED tags; a commit of the lane's own files only. Never push, stash or reset;
never switch the main checkout's branch. While three lanes run on the lead's laptop the suite is run as
`EMU_SLOTS=5 make test JOBS=5`. A piece that cannot be finished leaves a clean tree and its findings in the notes.

## 5. Integration

Once lane E has finished nothing else writes in the main checkout. The integration merges `soma/pickups` and
`soma/bosses` there with `git merge --no-ff`, each only if its notes say the suite was green at its last commit; keeps
every lane's blocks where they meet; checks that no RAM, tile or patch site is claimed twice; adds the rows, counts and
index lines lanes P and B asked for; runs `make test JOBS=10` and `make samus-mode`; commits. If the merged suite
cannot be made green with reasonable effort, the merge is taken back and the trunk left green. The worktrees and
branches are kept.

## 6. Round 2, for the orchestrator to start after the integration

In this order unless the lead says otherwise: the pictures not yet drawn (the Giant Ghost, Mandragora; the Slime's
animation, Buer's flames); the faults of `m8-soma-mode.md` 6; what the souls do to enemies and the balance piece (the
armour's and accessories' figures, the experience factor, Aria's LEVEL UP sign); the castle's 28 weapons drawn and
swung; the bosses after Zazabi; every other soul (a survey by kind first). The lidded one-block pockets
(`m8-soma-mode.md` 16) wait for the lead's choice.

## 7. For the orchestrator who resumes

Read the lane notes and the integration note in the notes folder, and `git log`. A note is a report, not proof: look at
the diff and the suite before telling the lead a piece is done. If round 1 was interrupted, start the pieces that are
left as Opus 5.5 agents with the same briefs (one writer per checkout at a time), then integrate as section 5 says.
Then start round 2 in the same way, and report to the lead: what was built, the image's SHA-1, what waits for them.

## 8. Round 1 done; round 2 as started (2026-11-17, night)

Round 1 ran as planned: nine agents, every piece committed, both branches merged (`bce0ffc`, `cda38bf`, `44fce04`),
191 emulator checks green by the integration's own run (`m8-soma-mode.md` 28 to 34, `m8-soma-pickups.md`,
`m8-soma-bosses.md`; the integration's note in the notes folder). Nobody has played the image yet.

Round 2, again one fresh Opus 5.5 agent a piece, each lane's first agent running the suite before it changes
anything:

| Lane | Where | Pieces, in order |
|---|---|---|
| E, engine | the main checkout | E5 the pictures (Giant Ghost, Mandragora, Flying Armor; then the Slime's animation, Buer's flames, the bat's and the dash's sounds, the ladder's pull-up); E6 the faults of `m8-soma-mode.md` 6 and his sprite loops skipping hidden and projectile-proof sprites; E7 what the souls do to enemies and the balance piece |
| P, pickups | worktree `.claude/worktrees/soma-r2-pickups`, branch `soma/r2-pickups` | P3 the Quarantine Bay's tank and the gaps the integration carried for this lane; P4 the first slice walked as Soma with real keys, blockers listed by owner |
| W, weapons | worktree `.claude/worktrees/soma-r2-weapons`, branch `soma/r2-weapons` | W1 the castle's 28 placed weapons drawn; W2 their swing classes |
| O, other souls | worktree `.claude/worktrees/soma-r2-souls`, branch `soma/r2-souls` | the survey by kind, then the first kind that is data only |
| I, integration | the main checkout, once lane E has finished | as section 5, for the three branches |

Who may write what, beyond section 2: lane E also has `src/soma/boss.c` this round (no boss lane) but not the swing's
functions and tables in `soma.c` and `soma_gfx.c`, which are lane W's; lane W puts what it can in a new
`src/soma/weapons.c`; lane O in a new `src/soma/souls.c` with small marked hooks. Reserved IWRAM: lane E
0x030061EC-0x030061FF, 0x03006398-0x030063FF and 0x0300648A-0x030064FF; lane P 0x03006500-0x0300653F; lane W
0x03006540-0x030065BF; lane O 0x030065C0-0x0300663F. OBJ tiles: lane E the rest of Samus's beam rows; lane W the sword
sheet's own (0x10-0x1F, 0x30-0x3F) and OBJ palette row 1. Round 3, not started: the bosses after Zazabi, the rest of
the souls in the survey's order, whatever the lead's first play turns up.

## 9. Round 2 done; round 3 planned, not started (2026-11-18)

Round 2 ran as planned: nine agents, every piece committed, the three branches merged (`ba1bd1f`, `84b51e6`,
`f7dfecd`, `1fbd7a3`). The orchestrator's own run of `make test JOBS=10` on the merged trunk: 187 unit tests and 214
emulator checks, all PASS; the playtest image's SHA-1 e48b267d87569d5bfa9410e2f7f1680ff9632ac1, as the integration's
note says. Lane P's walk (`m8-soma-pickups.md` 13): a new Soma walks by himself from the ship to the Quarantine Bay
(the double jump) and the Main Deck's data room (Slime), then everything is shut. Nobody has played the image.

Round 3 is not started: the account's weekly usage stood at 98 % when round 2 ended, and a round costs about 6 %. It
starts when the weekly allowance resets or on the lead's word, with the same rules (sections 2 to 4) and one fresh
Opus 5.5 agent a piece:

| Lane | Where | Pieces, in order |
|---|---|---|
| E, engine | the main checkout | E8 a weapon's attack read as a byte (Burtgang's 306: `combat.c` `sc_bal` and `swing_start` read record +0xA as a byte; Aria's is a halfword); E9 the walk's blockers 3 to 6 of `m8-soma-pickups.md` 13.3 (the Gerons' cost in MP and time, the stabilizer parasite immune to his swing, Sector 1 room 14's gate, the shot block at his feet in 2/0), re-walked with round 2's figures; E10 Aria's LEVEL UP sign (a free OBJ row measured first), the Giant Ghost's and Mandragora's sounds |
| P, pickups and placement | worktree `.claude/worktrees/soma-r3-pickups`, branch `soma/r3-pickups` | P5 the lead's placement decisions of `m8-soma-pickups.md` 13.6, once given; P6 the walk on, from where the decisions open it, as far as the slice goes; Samus at room 71; MARS's two metroid spots on the bare base |
| B, bosses | worktree `.claude/worktrees/soma-r3-bosses`, branch `soma/r3-bosses` | the item bosses after Zazabi in the placement's order (Serris, Yakuza, Nettori and on), as round 1 did the first three |
| O, other souls | worktree `.claude/worktrees/soma-r3-souls`, branch `soma/r3-souls` | the canisters in the survey's order (`m8-soma-souls.md`), the first canister's souls first |
| W, weapons | worktree `.claude/worktrees/soma-r3-weapons`, branch `soma/r3-weapons` | the guns' spark, case, muzzle and sounds; Valmanway's whip rule; the air box one frame behind |
| I, integration | the main checkout, once lane E has finished | as section 5 |

Reserved IWRAM beyond what is taken (read `m3-heroes.md` 6 first; lane E has no OBJ tiles left in Samus's beam rows):
lane P 0x03006660-0x0300669F, lane B 0x030066A0-0x030066FF, lane O 0x03006700-0x0300677F, lane W 0x03006780-0x030067BF,
lane E 0x030067C0-0x030067FF; each measured free with a canary before use. Waiting for the lead, not for an agent:
`m8-soma-pickups.md` 13.6 (Skeleton Blaze and Arachnus; Sector 2 room 31), the swing's reach on blocks and hatches
(`m8-soma-weapons.md`), the damage number's figure and the boss scale (`m8-soma-mode.md` 46 and 47), the lidded
pockets (`m8-soma-mode.md` 16).

## 10. Round 3 as started (2026-11-18): the lead's playtest notes first

Before round 3 started the lead asked for the ledge grab (built in this session, `m8-soma-mode.md` 52) and sent ten
playtest notes (`00-lead-directives.md`, 2026-11-18). The notes come first; section 9's pieces follow in the same lanes.
The weekly allowance had reset. Another session (Samus in the castle) writes in the main checkout at the same time, so
**every lane of round 3 works in a worktree**, the engine's too, and only the integration writes in the main checkout:
it merges a branch only when the other session's uncommitted files do not meet that branch's, and never commits files
it did not merge or write.

| Lane | Worktree, branch | Pieces, in order |
|---|---|---|
| E, engine | `soma-r3-engine`, `soma/r3-engine` | E8 the back-dash cancelling a swing as Aria does; E9 the Slime: gone at a door, hitting again after a ricochet; E10 red souls' strength (the spear = one missile); E11 his holding-up pose; E12 a weapon's attack read as a byte; E13 the walk's blockers 3-6 and the LEVEL UP sign (section 9) |
| P, pickups | `soma-r3-pickups`, `soma/r3-pickups` | P5 Grave Keeper out of the first canister; P6 Aria's item sprites at the station's spots; P7 a canister broken as Aria's, the souls flying into him; P8 the walk on past Arachnus's arena |
| X, X parasites | `soma-r3-x`, `soma/r3-x` | X1 green X for Soma; X2 the Gadora's red X in its colours |
| B, bosses | `soma-r3-bosses`, `soma/r3-bosses` | the item bosses after Zazabi in the placement's order |
| O, other souls | `soma-r3-souls`, `soma/r3-souls` | the canisters in the survey's order |
| I, integration | the main checkout | as section 5, with the rule above |

Who may write what: lane E the movement, swing and thrown-soul code (`soma.c`, `combat.c`, `soma_gfx.c`, `numbers.h`,
`boss.c` hooks); lane P `tools/soma_pickups.py`, the seed, `src/soma/pickups.c` and the Fusion item hooks; lane X
`life.c`'s X-parasite part and new hooks for the X's kind and palette; lane B `boss.c`; lane O `souls.c`. Elsewhere only
small hooks marked with the lane. Shared documents (`m8-soma-mode.md`, `m3-heroes.md`, `CLAUDE.md`, `tools/README.md`,
`docs/README.md`) are the integration's: lanes list what to add. Reserved IWRAM as section 9 (lane X:
0x03006800-0x0300683F); read `m3-heroes.md` 6 first: `struct Fault`'s spare bytes are `struct Bal`'s.

## 11. Which model does what (the lead, 2026-11-18: "Mind your usage")

From round 4 on (round 3 was already running on Opus 5.5), each agent is given the cheapest model that does the piece
as well:

| Model | Work |
|---|---|
| Opus 5.5 | measuring the vanilla game and building what changes behaviour in `src/`; patch sites and RAM claims; the integration's merges where lanes meet; any check that must prove a rule (choosing what to compare with vanilla, the mutation); judging a finding or a note before the lead hears of it |
| Sonnet 5.5 | well-bounded work on what an Opus piece has settled: extending a check to a case it names, a spike that dumps data on a known plan, generator and seed edits by a stated rule, the walker's runs and their blocker lists, write-ups of measured results, the integration's rows, counts and index lines, running the suite and sorting failures by owner |
| Haiku 5.5 | lookups: an address or symbol in `ref/`, which file holds a function, a value in a log or summary, a list of files or checks |

Guards, so that quality does not suffer: what a Sonnet or Haiku agent returns that a decision rests on is read by the
orchestrator or an Opus agent before it is acted on; a Sonnet piece that turns out to need measurement or a new rule
stops and says so, and the piece goes to Opus; code under `src/` that changes behaviour is not written by Haiku.


## 12. Round 3 done; round 4 planned (2026-11-18, night; run and done: section 13)

Round 3 merged at 62db874 (`m8-soma-mode.md` 53); the one note it left (Grave Keeper his from New) was built after it
in the main checkout (`m8-soma-pickups.md` 18, `m8-soma-mode.md` 54). Its six worktrees were removed after the check
that each was clean and merged (about 16 GB, nearly all test output); the branches `soma/r3-*` are kept.

Round 4 is what round 3 left that waits on no decision of the lead's, with each piece's model by section 11. Every
lane works in its own worktree and removes its images when done (the lead's wish to keep the disk small); the lead's
open questions (`m8-soma-mode.md` 53.5) are not chosen by any lane.

| Lane | Piece | Model | Done when |
|---|---|---|---|
| B | B4: Yakuza and Nettori fought as Soma (boss.c's rules as for Serris, Mega-X and the Wide Core-X), each measured against Fusion's own fight with Samus | Opus | a check per boss with a mutation; Nightmare, the Wave Core-X and Ridley listed as next |
| B | B5: `soma_boss.py`'s `heavy` mutation key, which names no define | Sonnet | the key names a define that breaks the heavy-weapon rule, and the mutation fails |
| O | O4: canister 2's souls (Zombie Officer, Iron Golem: yellow flags; Axe Armor, Skull Archer: red), measured in Aria first | Opus | each built and checked, as O2 and O3 were |
| E | E14: the Slime's end 64 px off the screen (Aria's rule is measured and read, `m8-soma-engine-r3.md` 2.6) | Opus | built; `soma-slimehits` or a new check proves it with a mutation |
| E | E15: the spear's and Mandragora's re-hit waits, measured in Aria (each hits a sprite once a throw on the station today) | Opus | measured; built if Aria's differ |
| P | P9: `set_slot_free(7)` checks only the index (17 of 130 sprite sets reach slot 7): the fix, with the check's case | Opus | built and checked with a mutation |
| P | P10: the walker on past 1/3, 2/5 and Zazabi, its blockers listed by owner as `m8-soma-pickups.md` 13.3 does | Sonnet | the list in `m8-soma-pickups.md`; anything that needs a new rule goes back to Opus |
| P | P11: the other 23 canisters taken by `soma-canister-break`'s station step (every canister's souls and box) | Sonnet | a check that runs them all within a minute, or two checks |
| I | Integration: merges, where lanes meet, the per-frame budget on MARS (`soma-weapon-gfx-mars-demo` is at the edge), rows and counts, the suite, the image | Opus (rows and counts Sonnet) | `make test` green, `make samus-mode`'s SHA-1 recorded |

Lookups any lane needs (an address in `ref/`, which file holds a function) go to Haiku.


## 13. Round 4 done; round 5 planned, not started (2026-11-19, night)

**Round 4** ran as eight lanes, each a session in its own worktree (the lead set the usage limit aside for it). The
integration branch `claude/r4-integration-d11520` merged them (`m8-soma-mode.md` 65). It went into
`m1/crossing-prototype` at 47fb990 on the lead's "Merge and rebuild", with a tree identical to the tested e85342e:
222 unit tests and 280 emulator checks pass there, and `make samus-mode` is a854bd7b (VERIFIED: rebuilt in the main
checkout, the same SHA-1). The lead is playing it. The eight worktrees are clean and their images removed; they and
their branches are kept until the lead says to remove the worktrees.

**Round 5** is what round 4 left, plus the lead's answers after it (`00-lead-directives.md`, "after round 4", ae18819),
plus the lead's notes from playing round 4 once they come. Those notes go in first, to the lane that owns the code, as
in round 3 (section 10). Models are chosen by section 11.

| Lane | Piece | Model | Done when |
|---|---|---|---|
| R (new) | **Enemy elements.** The station's enemies and bosses get Aria's weak and resist, by the lead's table: sectors 1-6, the Main Deck's zombies and Space Pirates, Kihunters' and Space Pirates' Curse, the bosses. Poison does nothing. First measure in Aria what weak and resist do to damage, and read Aria's attribute bits for "Sword". Then build a table from Fusion's area and sprite id to the elements, and apply it on every damage path of his: the swing, thrown weapons, red souls (their own elements), blue touches, the Doppelganger's sets. | Opus | a check per sector sample and per listed boss, with a mutation; the table's rows in a new `m11-soma-elements.md` |
| R | **The element's sound and graphic follow the table.** Rahab's ice and Mysteltain's holy sound are silent on a resisting enemy. Slash's own effect shows on a weakness. His souls' hits draw their element's hit graphic (`m8-soma-mode.md` 65.1, open). | Opus | check steps and a mutation |
| R | **Milican's Sword** (petrify) freezes as the Ice Missile does, on the enemies her Ice Missile freezes (Reading). The logic does not count it. | Opus | a check step and a mutation; nothing in the logic's records |
| O | **Red souls, part 1**, in the seed's canister order from canister 4: Ghost, Tiny Devil, Student Witch, Arachne, Fleaman, Evil Butcher, Altair, Mudman, Werewolf, Harpy, Une, and on. The seeking souls take any enemy and any boss (the lead). Lane O's 7.9 has the Ghost and the Tiny Devil measured already. Each soul is measured in Aria, with its sound, its element (lane R's table) and its place on the Wave Beam and Super Missile lists. | Opus | each soul with a check and a mutation, as round 4's |
| O | **Red souls, part 2:** the Super Missile souls not yet built (`combat.c` `SUPER_SOULS`) and the rest of the Wave Beam twelve (Beam Skeleton, Demon Lord, Legion, Lightning Doll, Nightmare, Valkyrie), so that the logic's lists name souls that work. Also the sounds round 4's souls lack, the blasts' graphics, and the Killer Fish's swim in water. | Opus | as above; the gate tests (`test_soma_gates.py`) still exact |
| O2 | **Blue and yellow souls:** the 17 blue souls (Creaking Skull among them, the twelfth Wave Beam soul), Witch's and Final Guard's guards on Fusion's secondary sprites, and the companions after Shadow Knight's pattern. The five flag yellows: Succubus, Flesh Golem, Dead Warrior, Peeping Eye (the station's hidden blocks shown), Erinys. The six with nothing to act on are marked as such. | Opus | as above |
| O2 | **The dive kick breaks blocks** and he bounces off them as off Aria's candles (measure the candle bounce in Aria): beam blocks only (the lead). | Opus | a check step per block kind and a mutation; the gate in the logic (with lane P) |
| B | **Nightmare, the Wave Core-X and Ridley** fought as Soma, each measured against Samus's fight (`m8-soma-bosses.md` 9.8). **The Omega Metroid** as in MARS (item 6 below). B.O.X. 2 listed, with what it needs of him. Each boss's elements come from lane R's table. | Opus | a check per boss with a mutation |
| S (new) | **A Soma in the SA-X's place** while Soma is the hero (item 7 below; the lead, ba8b2b1). The SA-X boss's first phase becomes a Soma recoloured red or black, with the set he wears at the fight's start: his weapon, his equipped red soul, his figures. Defeated, it kneels and becomes Fusion's own monster, then the Core-X. Measure first: the frame time with two Somas swinging on MARS, and the OBJ space the SA-X's slot and rows leave in phase 1. Then: his drawing for the sprite; his weapon's swing as an attack on the hero; his red soul through a narrow interface, agreed with lane O, which keeps adding souls. Its behaviour is a new AI that moves as Soma does (the lead: "Move like Soma"): his walk, jumps, back-dash and attack timing. Then his blue soul. | Opus | a check: the fight is won as Soma and ends in the monster and the Core-X; a check that the mirror's attacks hurt him; mutations for each; the frame-time figure |
| E | **The Samus Eater pits** hold him in Nettori's hall (`m8-soma-bosses.md` 9.4, `m8-soma-mode.md` 65.5). **The Novas' room:** `SOMA_DMA_TILES` on, with `soma-boss-charge`'s and `soma-x-red`'s bots re-tuned so they no longer hang on frame timing; then the heavy weapon's lag there measured again. Not measured yet: what a door does to his red souls, and a second UP+B while a soul's drops are out. | Opus (bots Sonnet) | built and checked with mutations; the lag figure recorded |
| P | **The LEVEL UP sign stands aside** where a canister holds the room's one free slot (Main Deck 35, Sector 3 room 19; the lead). **The walker** on past round 4's blockers (`m8-soma-pickups.md` 24): 1/14's gate, the blocks under his feet in 1/10 and 2/32, 2/0's tunnels, 2/5's Zoros shaft, damage at level 1. It should reach Zazabi. **The logic:** reachability between rooms for the heavy weapon before Mega-X (`tools/soma_logic.py` checks each item's own room only); the Sector 5 end of the Sector 4-5 tube read; the Wave Beam's souls counted only once built (Reading); the dive kick as a beam-block breaker where the block is under him (the walker's blocks in 1/10 and 2/32 may be these). | Opus (the walker's runs Sonnet) | the sign: a check step and a mutation; the walker's list by owner; the logic's tests |
| I | Integration: the merges, where lanes meet (lane R's table is read by O, O2 and B: merge R first or give them its interface early), the MARS frame budget (about 10-15 scanlines on the heaviest swing frame, `m8-soma-mode.md` 65.2), rows and counts, the suite, `make samus-mode`'s SHA-1. | Opus (rows and counts Sonnet) | `make test` green; the image's SHA-1 recorded |

**The lead's questions before round 5**, answered (`00-lead-directives.md`, "round 5's questions answered", 7f62546):

1. The dive kick breaks **beam blocks only**, and he bounces off each (lanes O2 and P).
2. The core bosses not on the lead's list (the Charge, Wide and Wave Core-X, and any other Core-X) are **neutral**;
   Mega Core keeps "Same as sector" (Reading) (lane R).
3. The Main Deck's other enemies are **weak to Sword** (lane R).
4. The Readings are **confirmed**: weak and resist take Aria's own effect on damage; a petrify hit freezes exactly what
   her Ice Missile freezes; Shadow Knight and the element hit graphics keep the one-slot rooms' slot while the LEVEL
   UP sign stands aside.
5. Round 5 runs as **parallel lanes, with no usage limit**.
6. **The Omega Metroid** follows MARS's rule (`00-lead-directives.md`, ac4dbd9): it is hurt only once the SA-X's
   core X is absorbed, then by every one of his weapons, weak to Ice (lane B; small: MARS's own test at MARS address
   0x0801006E answers for him too, his weapons' hits to be let through after it).
7. **A Soma fight in the SA-X's place, in round 5 (lane S)**: the lead, ba8b2b1: "Yes, add it to round 5"; it copies
   "The one he's wearing"; the SA-X's other appearances "stay as they are". What it takes, read in
   `ref/mf/src/sprites_AI/sa_x_boss.c` and `ref/mf/src/sa_x.c` (VERIFIED by reading; nothing measured yet):
   - The SA-X boss is one sprite with its own AI (running, spin and variable jumps, knockback, beam and missile
     shots) and its own Samus-like drawing (`SaXUpdateGraphicsAndDraw`). At 0 health it kneels (pose 0x52) for two
     seconds, copies the monster's graphics and palette (OBJ row 9) in, and spawns the monster as a new sprite
     (`SaXBossTransformingIntoMonster`). So a first phase replaced while Soma is the hero still ends in Fusion's own
     monster and Core-X.
   - The mirror would keep the SA-X sprite's slot, health, hitbox and defeat path. Its drawing becomes his body's
     frames with a red or black palette. Its shots become his weapon and souls, turned against the hero.
   - Its behaviour: Fusion's SA-X AI kept for when it runs, jumps and attacks (the cheaper way, a fight shaped like
     the SA-X's), or a new AI that moves as Soma does (back-dash, his jumps; more like Aria, more work).
   - Risks to measure first: frame time (about 10-15 scanlines spare on his heaviest swing frame on MARS, 65.2; a
     second heavy weapon drawn may lag); OBJ space (every palette row is in use while he plays; the SA-X's own slot and
     rows are free in phase 1 if its frames are not drawn: INFERRED); his souls' code is written for one owner hitting
     Fusion's sprites, so an enemy version of each soul is a refactor first.
   - Estimate (ASSUMED): a first version with the SA-X's AI, his drawing, his weapon, his equipped red soul and his
     figures, ending in the monster as now: 1.5-2.5 aw. Each further soul small once the soul code takes an owner; a
     Soma-like AI about 1-2 aw more.
   - **Its behaviour moves as Soma does** (the lead: "Move like Soma"): a new AI, not the SA-X's; about 1-2 aw on top
     of the first version's estimate (ASSUMED).

The round-4 Readings the lead judges in play are listed in `00-lead-directives.md` ("after round 4").

### 13.1 Round 5 as started (2026-11-19, night)

The lead: "Start round 5". Five lanes started at once from `m1/crossing-prototype` at a5016ec, each a session in its
own worktree: R (enemy elements), S (a Soma in the SA-X's place), O (red souls), O2 (blue and yellow souls, the dive
kick's blocks) and B (bosses). E (engine), P (pickups, the walker, the logic) and I (integration) wait for a free slot
(the app runs five sessions at once); they branch from `m1/crossing-prototype` as it is when they start. The lead's
notes from playing round 4 go to the lane that owns the code as they come. Lane R publishes its interface in the shared
notes (`lane-R-elements.md`) for O, O2, B and S; lane I merges R first.

### 13.2 Round 5 overnight (2026-11-20): the lead's notes from round 4, by lane

The lead played round 4's image, wrote 31 notes and asked for round 5 to be finished overnight and round 6 planned
(`00-lead-directives.md`, "2026-11-20", 4686185). Each note went to the lane owning the code, on that lane's round-5
branch; lane I merges the branches as they come and again at each new head. Two lanes were added: O2b (lane O2 ran out
of context; it continues from O2's 55f0813) and M2 (his menu and the Doppelganger; round 4's lanes M and D are closed).

| Lane | Branch | Round 5's own piece | The lead's notes tonight |
|---|---|---|---|
| R | `claude/r5-elements-383004` | done at a6d23d8 | what blocks Samus's shots blocks his attacks (Arachnus's shell, Nettori's plasma beam, the Sector 1 bulls and stabilizer shells); Rippers hurt only by his Screw Attack; damage scaling measured (a balance target goes to the lead); a sword's element sound on the hit |
| E | `claude/r5-engine-ac1797` | done at c5b3af3 | a red soul's end lag cancelled by the back-dash; the water's splash; Hippogryph's ceiling bonk; Black Panther under water with Skula; Catoblepas in mid-air; Mandragora while crouched; his slide breaks beam blocks; the pause sound after his landing pose (with M2) |
| B | `claude/r5-bosses-4df821` | done at 23d777e | the lag: Serris, Nettori, Nightmare, Sector 4 |
| O | `claude/r5-souls-red-3f0d7b` | twelve souls at ffe0269; part 2 goes on | Mandragora (50 MP, the Power Bomb's explosion, the whole screen); Waiter Skeleton and Killer Doll draw the enemies; the red souls' sounds; a thrown soul flies on when the set changes |
| O2 | `claude/r5-souls-other-8f4d1f` | done at 55f0813 (out of context) | none |
| O2b | from O2's 55f0813 | the companion drawer and the 13 blue souls of `m8-soma-souls.md` 19 | the blue and yellow souls' sounds |
| P | `lane-p-r5` | done at 04ce25c | canisters break by a hit; the pickup banner in one line if it fits; the Kagos of Sector 5 gone with Mandragora; Galamoth at once; the slide in the logic |
| M2 | new, from m1 at 4686185 | none | the Doppelganger's set shown on screen and switchable from the equip page; a consumable's sound; the pause sound after his landing pose; the Rune Ring |
| S | `claude/r5-sax-soma-ae3a1b` | the fight at ee97e47; its list goes on | the mirror's Slime, Mandragora, guardian souls and sounds |
| I | `claude/eager-lichterman-fc5181` | merges R, B, E, O and S (with the `reds_owner` switch), O2, P, then each new head | the suite; at the end the merge into `m1/crossing-prototype` and `make samus-mode` (a Reading of "finishing Round 5", directives) |

The charge beam equivalent is the lead's choice (14.2); nothing is built for it before the answer.

**The night's outcome (2026-11-20, morning).**
- **Merged into `m1/crossing-prototype` at eef1a85**, with a tree identical to lane I's tested 092694d. There: 243 unit
  tests OK and 329/329 emulator checks PASS in one run (lane I, `m8-soma-mode.md` 67). `make samus-mode` is
  f32ee8dc25f801547120190e764b1e385e2225f1 (VERIFIED: rebuilt in the main checkout, the same SHA-1 as lane I's).
- In it, the lead's 31 notes:
  - built: all but those waiting for an answer (14.1);
  - waiting, as Aria for now: Mandragora while crouched;
  - waiting, not built: Waiter Skeleton's and Killer Doll's draw of the enemies;
  - built, with a question attached: the damage scale (measured), the Ripper, the souls across a swap (14.1).
- In it, round 5's own pieces:
  - enemy elements;
  - Nightmare, Ridley, B.O.X. 2 and the Omega, and Nightmare's gravity (the lead answered in lane B's session);
  - the SA-X's Soma with its Slime, Mandragora, Buer, Flying Armor and sounds;
  - 30 more red souls (lanes O, O3, O4): Nemesis and Chronomage as figures, Killer Doll's throw only;
  - the blue companions (the drawer, Witch, Cagnazzo, Big Golem, Bone Pillar, Creaking Skull, Persephone), the flag
    yellows, Peeping Eye and the blue souls' songs;
  - the dive kick's and the slide's beam blocks, and the logic's counts.
- Lanes O, O2 and O2b ran out of context. Their work went on in agents of the coordinating session, each in its own
  worktree and merged by lane I:
  - O3 (`worktree-agent-af455b2e2b3dbbe80`), O4 (`worktree-agent-a3b8df17ea5b66f80`) and O2c
    (`worktree-agent-afb7d2c18399a537a`), all merged;
  - O5 (`worktree-agent-a4e94e44cdef32705`: Werejaguar, Weretiger, Balore, the Killer Fish's swim; the blasts'
    graphics written up, not built) finished after the merge and came in as a second merge, **5db1044**, with a tree
    identical to lane I's tested 96a6267: 243 unit tests OK and 331/331 emulator checks PASS in one run (lane I);
    `make samus-mode` **b6e1f7d4bfafbaa48fe25d9b6ceb2aedb1695aac** (VERIFIED: rebuilt in the main checkout, the same
    SHA-1 as lane I's).
  - O2d (`worktree-agent-a93b9a9d828e78f01`: Imp, Alastor, Death, and the familiars kept about him at a door) came
    in as the third merge, **042a257**, with a tree identical to lane I's tested fb14392: **243 unit tests OK and
    337/337 emulator checks PASS in one run** (lane I); `make samus-mode`
    **65cd5424772d123f00b771c2b5954a83341692e5** (VERIFIED: rebuilt in the main checkout, the same SHA-1 as lane
    I's). **Round 5 is complete in `m1/crossing-prototype`.**

## 14. Round 6 planned (2026-11-20; ready to start on the lead's word)

Round 6 is what round 5 leaves after the night, the lead's answers below, and the lead's notes from playing round 5's
image, which go first to the lane owning the code, as in rounds 3 to 5. The table below is settled
from the night's reports (13.2); a piece marked "by the answer" waits for the lead's answer in 14.1.

### 14.1 Questions for the lead (answered 2026-11-20, 6cf35ab; 14.3)

1. **A charge beam equivalent for bosses** (14.2): a heavy-weapon requirement, a charged swing, or both.
2. **Nightmare's gravity: answered** in lane B's session (2026-11-20: "Slow soma, but not make thrown souls fall");
   lane B built it that night (`m8-soma-bosses.md` 10.10, its own directives entry on `claude/r5-bosses-4df821`).
3. **The Omega's swipe before its X** (lane B, Reading): it takes his HP to 1, as it takes her energy, and the X gives
   back his maxima. Confirm?
4. **The damage scale** (lane R, `m11-soma-elements.md` 9 on `claude/r5-elements-383004` at 4a7f400; lane B 10.6).
   - Measured: no plain defect; each rule is applied once, and the 1s are Aria's own floors. The cause is a spread:
     - his swing is his Aria ATK / 10 everywhere: at level 1 the Knife 1.5 a hit, the Short Sword 1.8, Durandal 6.8,
       Claimh Solais 10.9; each area's toughest enemies (90-135 HP) take 60-90 Knife swings;
     - his red souls are pegged to Samus's missile (the spear 10, Mandragora 88);
     - on bosses a swing is / 2 (heavy weapons 34-79 a hit);
     - from Sector 4 on, the station's median enemy (6-10 HP) dies in 1-2 Durandal hits, where its castle areas' median
       takes 3-8;
     - damage taken follows the castle by area and looks as intended.
   - At full health (lane B): Ridley takes about 300 of his hits, mostly out of reach; the Omega about 7.5 minutes with
     45-HP swipes; a level-1 Soma dies in a few touches.
   - Lane R's options (none built):
     1. a per-area scale for his damage out, as his damage in already has, so each area paces like its castle areas;
     2. red and blue souls on the swing's scale instead of the missile's (the spear 1.9, as before 2026-11-18);
     3. a lower divisor for swings alone (5: Knife 3, Claimh Solais 22);
     4. bosses scaled by their own health instead of one constant (it meets the charge beam question).
   - 1 and 4 go together; 2 and 3 are alternatives.
4b. **Mandragora while crouched** (lane E, measured in Aria with `tools/spikes/soma-mode/upb_again.py` on
   `claude/r5-engine-ac1797`; the station does the same):
   - crouched, then UP+B with DOWN let go: he stands and throws on that frame (the standing throw);
   - DOWN+B while crouched: the crouched swing;
   - DOWN, UP and B held together (a keyboard can, a GBA d-pad cannot): the crouched swing, no throw.
   So Aria has no way to throw a red soul while staying crouched; on a keyboard the third case is likely what the lead
   met. Options (none built):
     1. DOWN+UP+B throws from the crouch, staying crouched (a keyboard or a pad that allows both directions only);
     2. DOWN+B throws the red soul while crouched instead of the crouched swing, when one is equipped and the throw is
        possible;
     3. R+B or L+B while crouched throws from the crouch (R is the blue souls' key, L the back-dash);
     4. as Aria (UP+B from a crouch stands and throws in one press), also allowed in a one-block tunnel where he cannot
        stand (today nothing happens there).
   And: Mandragora only, or every red soul?
4c. **Waiter Skeleton and Killer Doll drawing the enemies** (lane O3, `m8-soma-souls.md` 40.2 on the integration
   branch, 15.2 on lane O3's own; not built). In Aria neither does (read). Fusion's AIs read Samus's place in 48 AI
   files, through shared helpers and directly. In every option below, the chosen AIs would run with the dish's (or
   doll's) place in hers for their call only, so a sprite still hurts him where he is:
     1. (lane O3 recommends) the ordinary enemies only: no bosses, pads, items, event sprites or X parasites;
     2. as 1, with the X parasites flying to the dish;
     3. as 1, the bosses too (risky: their reads of her place also start events);
     4. detection only: the six shared helpers answer with the dish's place; an enemy may turn to it and still come at
        him (cheapest, partial).
   And: does an enemy that reaches the dish do anything to it (Aria's rests its 200 frames whatever touches it)?
4d. **Two souls out across a Doppelganger swap** (lane O3, 40.4, built as a Reading): a thrown soul now flies on when
   the set changes; two different souls' pictures cannot both be drawn (one tile run and row for red souls), so the new
   set's soul cannot be thrown until the old one has gone (UP+B swings meanwhile). Or should the old soul end when the
   new set's soul is thrown?
4e. **Mandragora's blast** (lane O3, 40.1, built): it hits each sprite once per Mandragora (the scream or the blast,
   not both), by Fusion's Power Bomb rule (50 to a sprite weak to power bombs), and only one Mandragora with its blast
   is out at a time. Confirm?
4f. **Lane O4's red souls** (`m8-soma-souls.md` 40.28 on the integration branch; built as stated, none chosen):
   - **Nemesis** (40.17): enemies lose him as in Aria (the same hook as 4c; lane O4 recommends), or their touch does
     no damage, or both? Built: its figure only.
   - **Chronomage** (40.19): for the time stop, the chosen sprites' AIs simply do not run (recommended), or Fusion's
     freeze, or bosses too? And the negative palettes and the held music? Built: its clock only.
   - **Killer Mantle** (40.22): Fusion's enemies have no MP for its HP/MP swap. Damage only (built), or a likeness of
     the swap?
   - **Red Minotaur** (40.25): its 64 x 64 axe does not fit the red souls' tiles: a smaller picture, none, or more OBJ
     tiles while it is out? Not built.
   - **Killer Doll's draw of the enemies** is 4c's question. Its throw is built; Aria's doll has no box, so it hurts
     nothing.
   - **Readings to confirm:** Kyoma Demon's invincibility timer is 187 (180 + 7: Fusion's touch hurts once the timer
     is under 8); Biphron and Skull Millione hit each sprite once per throw; Biphron draws and hits half its fires a
     frame, by turns (MARS lost frames otherwise).
4g. **Lane O2c's blue souls** (`m8-soma-souls.md` 28 and 30):
   - **Persephone's drain** (built as Aria's): each frame its box hurts a sprite gives him 5 HP, any sprite. Or only
     sprites with health, or heal the damage it deals, or no heal?
   - **Sky Fish's prayer** (not built): it costs all his MP while he kneels and gives a timed STR and LCK rise, and LCK
     means nothing on the station. As Aria (only STR counts), or give LCK a station meaning (a drop chance), or not
     built?
4h. **Lane O5's red souls** (`m8-soma-souls.md` 40.32-40.34):
   - **The Killer Fish's leap:** in Aria the leaping fish's box is off (measured), so it hurts only while it swims;
     the station's leaping fish has hurt sprites since round 4. Keep it, or as Aria?
   - **Effects drawn from Aria's common sheet** (the blasts, Needles' burst, Flame Demon's, the Gladiator's end, the
     fish's splash): they need palette rows 4, 6 and 7, and the red souls have one row (2). Leave them out; borrow one
     more Fusion OBJ row while a soul is out; draw Aria's shapes in row 2 with the wrong colours; or Fusion's own
     explosion for the blasts?
4i. **Lane O2d's blue souls** (`m8-soma-souls.md` 34-35): **Death's sickles:** the station keeps three at once;
   Aria allows seven (both measured runs held three at most). Keep three, or about 80 more bytes of RAM for seven?
   **Readings to confirm:** the familiars (Imp, Alastor, Death's sickles) take as targets every on-screen sprite a
   blue soul hurts, bosses' parts included (Aria tracks four enemies); their chance is the station's own; their places
   are kept about him at a door (not measured in Aria).
4a. **Black Panther and Rippers** (lane R, `m11-soma-elements.md` 10): Fusion's Ripper also dies to Samus's Speed
   Booster and shinespark (the same weakness bit as her Screw Attack). Should Black Panther's dash, his Speed Booster,
   kill a Ripper too? Built tonight as the Reading says: only Giant Ghost's body.
5. **The SA-X's monster and Core-X with Soma** (lane S, `m12-sax-soma.md` 9): today only a heavy weapon hurts the
   monster, on no boss scale. Should the monster and its core take every weapon of his, on the bosses' scale?
6. **Kicker Skeleton's spot** (lane P, `m8-soma-pickups.md` 29-31): the seed puts it in Sector 4 room 15, behind what
   only the dive kick opens (by the logic's model). From New, the same seed would reach Zazabi and seven heavy weapons
   before Mega-X. Tonight's slide breaking beam blocks may answer much of it (lane P counts it): the figures in the
   morning.
7. **The Readings recorded tonight** (`00-lead-directives.md`, 2026-11-20): what turns Samus's shots away turns his
   attacks away; Rippers hurt only by Giant Ghost's body; Mandragora hits every enemy on the screen as a Power Bomb;
   the dish and the doll draw the enemies that go for him; "finishing Round 5" merges it into m1. And the back-dash
   cancel: Aria cancels no red soul's throw with the back-dash (lane E measured the spear, Mandragora, the Merman and
   the Skeleton), so lane E built the lead's own rule: a ground throw is cancelled on the swing's frames and the soul
   flies on (`m8-soma-engine-r5.md` 7-14). Keep it?
8. **The worktrees:** round 4's eight; round 5's lane sessions' ten (R, S, O, O2, O2b, B, E, P, M2, I) and its
   agents' five (O3, O4, O2c, O5, O2d), kept until the lead says to remove them.

### 14.2 A charge beam equivalent for bosses: the options

What is built (VERIFIED by reading `src/soma/soma.c` `swing_hit`, `tools/soma_logic.py`, the user's Aria ROM's weapon
records +8 through `soma_logic.heavy_weapons`):

- A swing of a **heavy weapon** (Aria's class 1) counts as Fusion's **charged** beam against a sprite's weakness; every
  other weapon's swing is an uncharged beam; his red souls are missiles. Bosses take his damage on their own scale
  (`numbers.h` `BOSS_DMG_OUT_K`).
- Class 1 is 22 of Aria's 59 weapons: Broadsword, Scimitar, Claymore, Great Sword, Joyeuse, Dainslef, Ascalon, Claimh
  Solais, Final Sword, Bamboo Sword, Katana, Osafune, Onikiri, Kunitsuna, Yasutsuna, Muramasa, Hammer, Warhammer,
  Excalibur, Tallhammer, Battle Axe, Death's Sickle. Class 0 (18 swords and knives, Vjaya among them), class 2 (11
  spears and rapiers), class 3 (5 fists), class 4 (2 guns) and class 5 (Valmanway) are uncharged.
- Mega-X, the Charge Beam's boss, takes any weapon as charged (`m8-soma-mode.md` 58), and the logic asks for a heavy
  weapon before it (`m8-soma-bosses.md` 9.2): both stand, by the lead's two answers of 2026-11-19.
- The Charge Core-X's spot gives him Vjaya, a class-0 sword (the Soma seed).

**Option A: a heavy weapon is his Charge Beam.**
- The logic asks for a heavy weapon before every boss Samus needs the Charge Beam for. The boss list would be read from
  MARS's logic, ASSUMED to name them.
- The lead chooses two things:
  - **Which weapons count:** all 22 of class 1; the great swords alone (no katanas, hammers, axes or Death's Sickle);
    or a list.
  - **What the other weapons do to those bosses:** full damage (the requirement is only logic), part (half or a
    quarter), or nothing (only heavy weapons and souls).
- Cost: small, about 0.3 aw (ASSUMED): a boss rule in `boss.c` and rows in `soma_logic.py` `NEEDS`.
- The placement must put a heavy weapon before each such boss; the logic checks it.

**Option B: a charged swing.**
- Holding B charges and letting go swings once as a charged beam, with any weapon.
- The lead chooses:
  - the charge time (Fusion's beam charges in about a second);
  - the multiplier;
  - whether it costs MP;
  - whether it works in the air and crouched;
  - the picture and sound: Fusion's charge glow and sound on him, or Aria's (Aria has no charged attack: a new move).
- **Variant B1 (recommended):** the Charge Core-X's spot gives the charged swing in place of Vjaya, so it is Fusion's
  Charge Beam item and the randomizer places it as MARS places the Charge Beam. The logic then needs nothing new.
  Heavy weapons stay strong by their ATK and reach.
- Cost: about 1-1.5 aw (ASSUMED): the hold and release in his attack state, the charge's picture and sound, its
  weakness and damage, a check per stance.

**Both:** B for every weapon and A's heavy rule kept as now (heavy swings already charged). Cost as B.

### 14.3 Round 6 lanes (after the lead's answers, 6cf35ab)

The lead answered 14.1 on 2026-11-20 (`00-lead-directives.md`, "round 6's questions answered", 6cf35ab). Round 6
starts on the lead's word, each lane a session in its own worktree from `m1/crossing-prototype`.

| Lane | Piece | Model |
|---|---|---|
| I | The lead's notes from playing round 5's image (65cd5424), to the lane owning the code, first; the merges, the suite, the image; a new Soma starts with Kicker Skeleton in the playtest image (the lead: "for now") | Opus (rows Sonnet) |
| C (new) | **The charged swing**: hold B, let go; Fusion's charge time and charged multiplier, no MP, standing, in the air and crouched; Fusion's glow and sound tried on him; the Charge Core-X's spot gives it in place of Vjaya (B1) with the seed and the logic; the SA-X's monster hurt only by charged strikes and its Core-X only by red souls (with lane S) | Opus |
| R | His weapons' swings scaled up a little, red souls unchanged (figures for the lead); Black Panther's dash kills a Ripper | Opus |
| O | Red souls: Waiter Skeleton and Killer Doll draw every enemy that goes for him and the X parasites, no boss (Killer Doll only draws); Nemesis hides him from the enemies' AIs (the same hook); Chronomage stops the same set's AIs with Aria's negative palettes and held music; Killer Mantle kills at once Gold Space Pirates, Kagos, Rippers, Namihe, Fune, Gerubus and Powamps (Powamps in the logic, with lane P); Red Minotaur with more OBJ tiles if they can be found; Biphron's hits as Aria's (measure); the Killer Fish hurts only while it swims; the blasts end in Fusion's explosion | Opus |
| O2 | Blue souls: Persephone heals only from sprites with health; Sky Fish's prayer at a high MP rate per second, STR only; Death's seven sickles if not too hard (RAM from the coordinating session); Devil, Manticore and Curly once lane E's hook draws his body as the demon | Opus |
| E | The back-dash as Aria: after a red soul used in mid-air, the back-dash on landing cancels the landing lag (measure the window); the night's ground-throw cancel removed. Mandragora from a crouch as Aria, also in a one-block tunnel. A throw's pose ends on landing and the air throw shows pose 49, as Aria. A `soma_gfx.c` hook to draw an Aria player animation by id (for lane O2's Devil family). The survey of Aria's player-1 sounds `sound.c` refuses | Opus |
| P | Kicker Skeleton from New in the playtest seed (with lane I); Powamps passed by Killer Mantle in the logic; the walker on past Zazabi; the logic between rooms | Opus (runs Sonnet) |
| S | The mirror's leftovers (`m12-sax-soma.md` 12); with lane C, the monster and Core-X rules | Opus |
| M2 | (optional) Aria's Chaos Ring and the status that drains MP, if the lead wants them | Sonnet |

### 14.4 Round 6 as started (2026-11-20)

The lead: "Start round 6". Lanes from `m1/crossing-prototype` at 92d4f92, each a session in its own worktree; IWRAM
given per lane in the shared notes' `r6-ram.md` (0x03006E60-0x03006F7F among C, E, O, O2, R and P; lanes S and O keep
their round-5 leftovers; 0x03006F80-0x03006FFF not given). The app starts five sessions at once: I, C, R, O and O2
started; E, P and S wait on cards for the lead to start (task_ceadcd60, task_867fcd90, task_f1c60f39). Lane M2's
optional row (the Chaos Ring and the MP-draining status) was not started: the lead has not asked for it. Remote Control
was turned on for the coordinating session; the setting that connects new sessions to it was refused by the auto-mode
classifier, so it is the lead's to set in Settings.

### 14.5 Round 6: for the lead, as the lanes report

- **Lane R (d5bd758, `m11-soma-elements.md` 13-15):** his weapons' swings x 3/2 on sprites that are no boss
  (`numbers.h` `SOMA_SWING_NUM` / `SOMA_SWING_DEN`: one number to change in play); souls, bosses and Zazabi's 10
  unchanged. A Knife swing at level 1 goes from 1.5 to 2.2 (Samus's beam is 2), Durandal from 6.8 to 10.2 (a missile is
  10); the spear stays 10. Bosses unchanged (a swing there already matches the spear). Black Panther's dash kills a
  Ripper.
- **Lane C (1ffa181, `m13-charged-swing.md`):** Fusion's charge measured on Samus: full on the 64th frame held, x5 (a
  Charge Beam part does 2, charged 10), sounds 0xE1, 0xE2 and 0xED, a glow of four palette steps. His charged swing
  matches it at any weapon, standing, in the air and crouched, at no MP; the Charge Core-X gives it in place of Vjaya.
  For the lead:
  - **Vjaya is now given nowhere** (Reading).
  - The glow and sounds were checked against Fusion's frames, not judged by eye or ear; 0xED replaces his weapon's
    swing sound on the charged swing. Fusion's charging particle and muzzle flare are not built.
  - **Reading:** a heavy weapon's charged swing is x5 too.
  - **Strength:** a charged level-1 Knife on a boss does about 37.5, where Samus's charged shot does 10 (lane R's
    figure): judge in play; a lower multiplier on bosses is one change.
- **Lane S (bd2fe76, `m12-sax-soma.md` 13):** measured with Samus first: the SA-X's monster (600 HP) takes only the
  charged beam; its Core-X is hurt only through its eye, by missiles. Built: the monster takes only his charged strikes
  (the charged swing or a heavy weapon), the Core-X only his red souls; the mirror's dive kick. For the lead:
  - **Reading:** the monster and Core-X on the bosses' list both ways: a charged Durandal swing takes 170 (four kill
    the monster), a new Soma's charged Knife 37; and the monster's touch now costs him 89 HP instead of 13 (one line in
    `boss.c` to undo). Confirm or reject.
  - The mirror throwing **Catoblepas**: should it freeze or petrify him, slow him, or only hurt?
  - **Alura Une and Persephone** for the mirror: should the SA-X heal, and on what scale?
  - **Giant Ghost** for the mirror: a picture only, or should its body hurt him?
- **Lane E (76f0a46, `m8-soma-engine-r6.md`):** measured in Aria: an air throw ends on the landing frame and from that
  frame every key acts; **Aria has no landing lag after an air throw**. The lag the lead met was the station's (its air
  throw ran on as a ground throw after landing). Built as Aria: the throw ends on landing, the air throw shows pose 49,
  round 5's ground-throw cancel removed; Mandragora thrown from the crouch in a one-block tunnel; lane O2's pose hook
  adopted; Aria's player-1 songs now play (the Gladiator's 0x15F among them; Skull Millione's 0xC9 always played). For
  the lead:
  - From the landing frame he can back-dash, and also swing, jump or walk, as in Aria. Did the lead mean only the
    back-dash should cut what is left of the throw (a rule over Aria's)?
  - In a one-block tunnel only Mandragora is thrown from the crouch (the soul the lead named); other red souls do Aria's
    crouched swing there. Every red soul too?
  - **Readings to judge in play:** in the tunnel he keeps his crouch pose and Mandragora appears 12 px over his feet,
    not 26; DOWN+UP+B is the crouched swing; player-1 songs share a group with his swing sound and can cut each other;
    the Gladiator's landing song needs a contact faster than 0.5 px a frame.
  - Not built: the SA-X's Soma still shows pose 22 for its air throw and throws on after landing (`mirror.c`).
- **Lane P (9ba288d, `m8-soma-pickups.md` 38-43):** a new Soma starts with Kicker Skeleton (the kick works after a
  double jump, so in practice after Malphas); Powamps are walls in the logic until Killer Mantle (measured), Giant Ghost
  or Black Panther (Readings); Mega-X's rule takes a heavy weapon or the charged swing; the walker reached Zazabi's room.
  With this seed the logic gathers 106 rows before Mega-X, Zazabi among them, the charged swing (row 3) and seven heavy
  weapons. MARS's own Powamp logic is not in any local clone (reading it needs a download: the lead's to approve). For
  the lead:
  - Kicker Skeleton's old spot (Sector 4 room 15) keeps a canister of the other three souls (Reading), and **Vjaya is
    now given nowhere**: should Vjaya get a spot?
  - Should the Giant Ghost and Black Panther count as passing Powamps (built as a Reading), and should freezing?
  - Should Mega-X accept the charged swing as well as a heavy weapon (built as a Reading)?
  - Sector 2's white hatches in 2/14 and 2/19 stayed shut to the walker though the logic counts them open: what opens
    them is not read yet (lane P's next step).

### 14.6 Round 6's integration done (2026-11-20)

Lane I's `claude/r6-integration-269128` at **5a47e4d** has all seven lanes (C, R, O, O2, S, E, P): **254 unit tests OK
and 353/353 emulator checks PASS in one run** (at d34c063; 5a47e4d adds documents only), `make samus-mode`
**658da293be58e1c2571917625f1cc72b91071f10**, `make demo` 40bd94f0 (lane I, `m8-soma-mode.md` 69). In the image
(lane I, read from the image's own tables and checked by `soma-mode` and `soma-pickups-major`): a new Soma starts with
Grave Keeper and Kicker Skeleton (abilities 0x09; the kick acts only after a double jump, so once he has Malphas), and
the Charge Core-X gives the charged swing. The image was sent to the lead zipped (`build/playtest/`, git-ignored).
MARS's frame margin about 45-55 scanlines, as at round 5's end. Not yet merged into `m1/crossing-prototype`: that waits
for the lead's word. Open for round 7: the mirror's air throw (pose 22, throws on after landing); a blue companion and
Red Minotaur's axe out at once not run; Sector 2's white hatches in rooms 14 and 19 stop the walker; and the lead's
questions of 14.5.
- **MARS's logic (the download the lead approved, 2026-11-20):** MARS's organisation on GitHub publishes three
  repositories only: `mars-fusion-asm` and `mars-patcher-py` (both already cloned under `ref/`) and `mars-mzm-decomp`
  (VERIFIED: the GitHub API's list of the organisation's public repositories, read 2026-11-20). Its logic (the
  randomizer's own requirements, the Powamps among them) is in none of them, so there was nothing to download; lane P's
  Powamp rule stays as read from Fusion's code. Nothing was downloaded.
- **The quick batch (the lead, 2026-11-20, 5c35179)** on lane I's branch: C (the charged swing x 3, 8fab40b), E (no red
  soul thrown from a crouch, as Aria: all 55 checked; 5641fd3), P (a frozen Powamp in the logic, c6f41f2), S (the
  mirror's Catoblepas petrifies Soma, its Alura Une and Persephone heal the SA-X; f7528a8). At f7528a8: **258 unit tests
  OK and 354/354 emulator checks PASS in one run**; `make samus-mode` **8bab6808110fb14fd62828f155c56c1e57f45fce**, the
  image sent to the lead before the suite ended (built by the coordinating session at the same commit; lane I's build
  after the suite gives the same SHA-1, and lane I confirmed Kicker Skeleton from New, the charged swing at the Charge
  Core-X and CHG_MUL 3 in it). Not built: the mirror's Giant Ghost reflecting projectiles (about 1 aw, mostly lane O's
  files; `m12-sax-soma.md` 14.4), for round 7. Round 6 is merged into m1 after the lead plays.

## 15. Round 6 merged; its playtest batch (2026-11-21)

**Round 6 is in `m1/crossing-prototype` at 8f3fcbc** (the lead: "After I play"), with a tree identical in code to
lane I's tested f7528a8 (258 unit tests OK, 354/354 emulator checks PASS in one run); `make samus-mode` 8bab6808
(VERIFIED: rebuilt in the main checkout, the same SHA-1 as the image the lead played).

**The playtest batch.** The lead's notes of 2026-11-21 (`00-lead-directives.md`, two entries) go to the lanes owning
the code, each lane from m1 at 8f3fcbc or later, as one batch with one suite (the lead's rule for fixes,
2026-11-18); lane I merges and builds the image. RAM from the pool (`r6-ram.md`, "playtest batch").

| Lane | The lead's notes |
|---|---|
| C | Only the charged swing is charge damage: heavy weapons' swings no longer count as charged; Mega-X, its shields and the SA-X's monster take only the charged swing (Mega-X's "any weapon" rule ends); `soma_charged_strike()` the charged swing alone |
| R | Buer must not hurt Super Missile Gerons; the weapons' multi-hits against Aria's (Cutall named); Giant Ghost breaks every block Screw Attack breaks, reliably, and kills at once any enemy he touches while it is on |
| O | Mandragora breaks blocks and hurts only in its Power Bomb animation, once, as Fusion's; Bomber Armor as a second Mandragora (Fusion's Power Bomb picture, screen wipe, damage, every block); the pause during a Power Bomb (compare Fusion); Waiter Skeleton's curry breaks blocks it lands on after Aria's delay; Chronomage freezes every chosen sprite, the Space Pirates and their beams too; the Gladiator's behaviour and pictures; Demon Lord's shots (three?) against Aria's; the red souls' multi-hits against Aria's (the Skeleton, Nightmare named) |
| O2 | The companions that do not appear (Creaking Skull and the familiars in the B.O.X. fight and elsewhere, Big Golem, the blue souls in the X-B.O.X. fight); the rush souls' colours; Sky Fish's and Alura Une's pictures; Headhunter and Lubicant's stats; the blue souls' multi-hits against Aria's |
| E | The dive kick's hard fall as Aria's (none from a low height) and the Giant Bat cancelling a hard fall's end lag; the air slide by context (the lead's choice); Mandragora's throw in a one-tile gap with UP+B again, and no UP+DOWN input anywhere; Undine's water surface; Hippogryph under water only with Skula; the Giant Bat and Buer's bounce under water with Skula; the location banners' colours spoilt by a kill's effect and Hippogryph's bonk (free-slot users stand aside while a banner shows) |
| P | Canisters broken by the slide, the dive kick, Black Panther, every blue soul and anything that does damage; the canister graphics in the Habitation Deck's animal room and Sector 4's Eastern Reservoir; the pickup texts (Giant Skeleton, Quetzalcoatl and the rest; Hippogryph's "mid-jump"); Elfin Robe's label colour; the recharge room's text centring; the logic: the dive kick for B.O.X. and X-B.O.X., Bomber Armor as a Power Bomb source, the charged swing (not a heavy weapon) before Mega-X |
| B (new) | Arachnus's wall rumble knocks him off a ledge grab (as Samus); Buer and Mandragora do not hurt a Core-X, only the other red souls; B.O.X. and X-B.O.X.: a wider opening from above, ten dive kicks kill each (a boss-only figure), a charged swing of an overhead weapon hits them; Yakuza's slam does damage and does not regrab him at once (compare Fusion's throw and invincibility); Ridley's grab softlock |
| I | The merges, one suite, `make samus-mode`, the image sent to the lead zipped |

### 15.1 The playtest batch: for the lead, as the lanes report

- **Pausing during a Power Bomb** (lane O): Fusion itself refuses the pause while a Power Bomb is placed or exploding
  (mf `process_pause_press.c`, the same bytes on all three bases), so Samus cannot pause during hers either; the
  station already matches Fusion, and nothing was changed. If the lead wants his menu during the blast, that would be a
  rule over Fusion's: the lead's choice.
- **Companions in rooms with no free sprite slot** (lane O2, measured in X-B.O.X.'s room): drawn in the red souls'
  tiles while no red soul is out, parts that do not fit left out (Creaking Skull shows 7 of its 8 halves); a red soul
  thrown takes the tiles back.
- **Mega-X and his red souls** (lane C, Reading): the charged swing alone is charge damage, and Mega-X's "any weapon"
  rule ends for swings; his red souls keep hurting Mega-X as the lead's 2026-11-19 answer had it (the new answer named
  the any-weapon and heavy rules, not the souls). Confirm?
- **Black Panther's box and Witch's bolts** (lane O2, not changed): in Aria Black Panther's hit box is 48 x 48 (12 px
  behind to 35 in front, 40 up to 7 below) where the station uses his body; Aria's Witch sends a bolt per repelled shot,
  the station one at a time. As Aria?
- **Basilisk** (lane O2, not changed): it is left out of his menu's ATT and DEF figures (its effect on his swing and
  DEF works). Also: the Sector 3 B.O.X. room and Big Golem's room were not visited; INFERRED to be the same no-free-slot
  rooms as X-B.O.X.'s, which the companions' fallback now covers.
- **Black Panther and Gerons** (lane R): Fusion's Speed Booster also kills Gerons on touch; the dash kills only
  Rippers and the other speed/screw-only sprites (Kago, Zoro cocoon, Powamp), as the lead named Rippers. Should the dash
  kill Gerons too?
- **A charged swing of a multi-hit weapon** (lane R, for lane C): Cutall, Vjaya, the katanas, the Tallhammer, the
  Kaiser Knuckle and Mach Punch now hit twice and Gungner three times, at Aria's frames; a charged swing takes x 3 on
  every hit, where Fusion's charged shot hits once. Charge every hit, or the first only?
- **Giant Ghost** (lane R, Reading): its touch kills what Fusion's screw attack kills, which includes both Gerons and
  Arachnus's body (Fusion makes them weak to it).
- **Demon Lord's shots** (lane O, measured in Aria, not changed): Aria's Demon Lord makes one ball, plus small trail
  effects from its common sheet that may look like more balls; the trail is one of the common-sheet effects left out
  for want of a palette row (14.5's question, answered "Fusion's explosion for the blasts" only). Flame Demon is the soul
  with three or five.
- **A boss's need gates its whole room** (lane P, Reading): without the dive kick the logic passes neither B.O.X.'s
  room (3/23) nor X-B.O.X.'s (6/16), nor takes a spot there; Mega-X's room likewise without the charged swing. Or only
  the boss's reward?
- **Canisters in rooms whose sprite set fills every slot** (lane P, Reading): Main Deck room 69 (the animals) and
  Sector 4 room 6 (the Eastern Reservoir) now draw the canister in the second slot of the room's message-box sprite,
  standing aside while any box is up (ASSUMED: no box there reuses the set's graphics without reloading them). Right?
- **Hippogryph's text:** Aria's own string says "lid-jump"; it now reads "mid-jump" in the box and the menu. If the
  lead meant another wording, which?
- **Gerons in the logic** (lane P): the logic does not model Gerons, so lane R's Geron rule changed nothing there; they
  could be added as the Powamps were.
- **The dive kick without a double jump** (lane E, Reading): "after a rebound too" was read as dropping the
  "Only after double jump" rule, so a plain jump's DOWN+A now kicks (except where a one-tile opening is ahead: the air
  slide). Keep, or keep the double-jump rule except after a rebound (one condition)? If kept, the logic's dive kick
  needs Kicker Skeleton alone, not Malphas too (lane P's rule today).
- **The air slide's reach** (lane E): "right ahead" is the slide's own travel, 53.6 px, with the opening's row at his
  feet and solid cells above and below it. Right in play?
- **The dive kick's hard landing** (lane E, measured in Aria): a kick of 9 frames or more to the landing (from 46.1 px
  or higher) lands hard, 8 or fewer lands as an ordinary landing; R during the hard landing starts the Giant Bat from
  the frame after the landing, as Aria.
- **Buer's hop in water with Skula** (lane E): it works in the checks (a 37 px hop with Skula, none without); the lead's
  case was not reproduced. A likely cause: R while crouched with the wheels already out puts them away instead of
  hopping. Which room, and were the wheels out?
- **Undine** (lane E): the fall through the surface was traced to Fusion's moving water line (a rising line sank him);
  built and checked on a moved line, not in the lead's own room.
- **The curry** (lane O-c, measured in Aria's room 04-04): Aria's dish hits a breakable wall every 41 frames while it
  rests, and the wall (HP 3) breaks on the fourth hit, 123 frames after the landing; built so on the station: the
  resting dish breaks the cells under its box 123 frames after landing, as a missile breaks them (shot and missile
  blocks). Readings: only the cells under its box (a dish beside a block breaks nothing); each dish needs its own 123
  frames (station blocks have no HP to carry over); a dish landing more than 77 frames after the throw breaks nothing
  (it is gone at frame 200). Not built: Aria's debris and sound on the first three hits (the "heat" before the break).
- **Lane B (887b64a, `m8-soma-bosses.md` 12):** Arachnus's rumble knocks him off a ledge (and Arachnus now rolls at a
  hanging Soma as at Samus); a Core-X takes only red souls with the missile weakness; B.O.X. and X-B.O.X. have a wider
  opening from above, ten dive kicks kill each, and a charged overhead swing hits through the covers; Yakuza's slam
  costs 289 (the boss rule), control back after 19-20 frames with 47 frames of invincibility, as Samus's; Ridley's grab
  during his knockback no longer holds him for good. For the lead:
  - **Yakuza's re-grab:** standing still after the slam he is grabbed again 83 frames later, Samus at 317 (Yakuza's
    sweep passes over his 28 px body, not her taller one); moving either way escapes it. Should Yakuza's grab test use
    Samus's height for him? Not built.
  - **Readings:** the slam's 289 (a level-1 Soma, 320 HP, survives one only just); "only red souls" also stops the
    dive kick hurting a Core-X; the B.O.X. opening's size and "from above" (his feet over the centre's top).
  - **B.O.X.'s scale:** B.O.X. (0x62) is not on `boss.c`'s list and X-B.O.X. is, so a charged Broadsword hit does 13
    on B.O.X.'s centre against 45 on X-B.O.X.'s, and B.O.X.'s touches do not use the boss rule. Put B.O.X. on the list?
- **His per-frame cost** (lane I, decided by the coordinating session): `soma-cost`'s walking figure in the Novas'
  room rose from 9.80 lines (90c1df1) to 10.03 on vanilla and 10.05 on MARS across the batch's lanes, no single cause,
  with no lag (60 of 60 game frames); its budget was raised from 10.0 to 10.5 with that measurement recorded. Trimming
  per-frame work is for round 7.

### 15.2 The playtest batch done (2026-11-21)

Lane I's `claude/r6-integration-269128` at **683ab2d** holds every lane of the batch (C, R, O and O-c, O2, E, P, S, B):
262 unit tests, 360 emulator checks; the batch's one full suite at 6ce29fa failed four, which pass after their
repairs (`soma-cost`'s walking budget, 15.1; `soma-souls-stats`). `make samus-mode` **6b11c12c940624ff4810d30363c04400e115c1cb**
(lane I confirmed in the image Kicker Skeleton from New, the charged swing at the Charge Core-X and x 3). Lane S's
`tools/gomode_save.py` made the go-mode save for that image (level 30, Claimh Solais, Dracula's Tunic, Satan's Ring;
everything the seed places; Main Deck room 44, saved by the station; its check: Continue there, the walk into the
Operations Deck and the SA-X's Soma taking the fight), `.sav` SHA-1 b77620888ae8defead5666fe13da8d0a1af5c514. Both were
sent to the lead zipped (`build/playtest/`, git-ignored). Not merged into m1: that waits for the lead's word, as round 6
did. The lead's questions are 15.1.

### 15.3 The second small batch: for the lead, as the lanes report

- **The dive kick after a rebound** (lane E, a11b896): the kick needs the double jump again; at a rebound the flag is
  set, so DOWN+A straight after a rebound kicks again (the Reading of "Only a double jump after a rebound"; Aria's own
  rebound clears it). On a single jump DOWN+A is Aria's: the double jump (the air slide when a one-tile opening is
  ahead). If the lead meant that a rebound gives back only the double jump, it is one line in `souls.c` (the `double`
  mutation's rule).
- **The go-mode save** (lane S, e0da034): every red, blue, yellow and ability soul; every weapon, armour and accessory;
  Aria's 32 items at Aria's maximum (9 a consumable, 1 a key item); all 103 MARS minor locations; level 30; his best gear
  among everything (Death's Sickle, Demon's Mail, Satan's Ring). Equipped souls left for the lead.
- **The curry at 41 frames** (lane O-c, 546b817): a dish that falls through a broken block and lands again counts
  again from that landing, so it may break a stack of blocks, about one every 41 frames, within its 200 frames
  (INFERRED from the code, not run); a dish landing more than 159 frames after the throw breaks nothing.
- **The second small batch done:** lane I's `claude/r6-integration-269128` at **cae016d** (C 14b9cad, O2 5b72014, E
  a11b896, O-c 546b817, B 79cdcb8, P c5c5ff7, S e0da034, R ee8a6fc): **265 unit tests OK and 360/360 emulator checks
  PASS in one run** (lane I, at 0d8895c; lane R's last step run alone after); `make samus-mode`
  **cb3049717fe3ccc522fb5f6bd1e5c95057867af0** (Kicker Skeleton from New, the charged swing at the Charge Core-X and x 3
  confirmed in the image by lane I). Lane S's full 100% go-mode save for it (every soul, weapon, armour, accessory and
  item; all 103 MARS minor locations; level 30; Death's Sickle, Demon's Mail, Satan's Ring; its check held on Continue),
  `.sav` SHA-1 e3db6920f7171d82daee5a46198224b8ca8ee894. Both sent to the lead zipped (`build/playtest/`). Not in m1:
  waits for the lead's word.

### 15.4 The third batch: for the lead, as the lanes report

- **The Hard Mode and Boss Rush items and the Chaos Ring** (lane P, 85ae27e, read from the user's Aria ROM): Hard Mode
  gives Kaiser Knuckle, Death's Sickle, Death's Robe, Silver Gun and Tear Of Blood; Boss Rush gives Valmanway (under
  4:00), Positron Rifle (under 5:00) and Excalibur (under 6:00); the Chaos Ring is the castle's all-souls pickup. **All
  nine were already in the 100% save the lead played** (the full save gives every weapon and every armour and
  accessory); the save now names them and its check confirms each. Did his menu not show them? If not, that is a
  separate fault to find.
- **The pool** (lane P, Readings): the nine take the spots of the pool's nine surplus MP items (eight rows of the
  playtest seed change: 70, 76, 79, 88, 90, 112, 116, 120; the logic's answer unchanged); **the Chaos Ring is drawn in
  1 seed in 32** (it makes every soul free), its spot keeping its MP item otherwise. The figure and the spots are for
  the lead to judge.
- **The Chaos Ring's effect** (lane P, measured in Aria): worn, his MP is his maximum every frame. The mirror (the
  SA-X's Soma) keeps its own MP rule and ignores the Rune Ring and the Chaos Ring (lane S's code; not built).
- **The mirror** (lane S, e30c034, `m12-sax-soma.md` 16): its sword hits throw him as Aria's big hits do (a hit over a
  quarter of his most HP throws him even on the ground, measured); it follows his set mid-fight (checked with a
  Doppelganger swap; the menu's own close is INFERRED to do the same); every weapon class works for it; its Cockatrice
  petrifies him; its Chronomage slows him to half speed for 300 frames; the passage to the monster whitens the mirror and
  fades Fusion's own transformation in; the SA-X's picture in the Omega cutscene was spoilt by his tile transfer, now
  repaired (and every other SA-X Fusion draws while he is the hero). For the lead:
  - Is **half** right for the Chronomage slowdown, or milder (2 frames in 3), harsher (1 in 3) or shorter?
  - Should **Aria's quarter-HP throw** apply to every hit on the station (bosses would then often throw him too), or
    only the mirror's (as built)?
  - Should the mirror's Chronomage show **Aria's negative palettes** too (lane O's `sight.c` effect)?
  - Keep Aria's **short, downward Cockatrice beam** for the mirror (it throws only within about 40 px), or give it reach?
- **The final sequence** (lane B, 3417783, `m8-soma-bosses.md` 13): the Omega's 1-HP swipe throws him with Samus's
  speeds (130 px to the wall; before, Fusion's push slid him 98 px on his knees); every slash after the X costs exactly
  100; the escape timer and the gunship's beam were spoilt by his hit effects and LEVEL UP sign taking Fusion's escape
  graphics slot (OBJ tiles 0x3C0-0x3FF, row 15): that slot is Fusion's while an escape is on. For the lead:
  - **The throw** (Reading): his own hurt picture and fall with her speeds, then Aria's landing picture, about half a
    second on one knee, before he kneels; Samus kneels the moment she lands. Should he too?
  - **"Always 100HP"** (Reading): 100 whatever his defence, armour or guarding souls (Final Guard, Iron Golem).
  - **No room for his pictures in the Omega's room during the escape**: every slot is Fusion's there, so his hit effects
    and the LEVEL UP sign's picture do not show (its song and pause stay). Acceptable, or borrow tiles elsewhere?
  - **"Warp tunnel"** (Reading): taken to be the gunship's beam, now repaired; the ending cutscene matched Samus's from
    its 12th frame. If the lead meant a moment of the ending, which?
  - Found, not repaired: in the ending's first black frames a one-pixel line at y 19 (white with Samus, green with Soma)
    for a few frames.
- **The nine items in the 100% save** (lane P, 2583ae2, `m8-soma-pickups.md` 51): not reproduced. The save made again
  is byte-identical to the one sent with cb304971 (e3db6920), and on Continue both his station EQUIP lists (HAND 59,
  BODY 25, ACCESSORY 20) and Aria's own castle EQUIP list every one of the nine (pictures under `build/gomode-save/`
  in lane P's worktree). The save's check now opens the menu and finds each of the nine (step `menu`, mutation
  `listcap`). Question for the lead: on Continue, was his weapon Death's Sickle (this save) or Claimh Solais (the
  earlier seed-only save b7762088, which holds none of the nine)? The guns and Boss Rush prizes are on the HAND list's
  last pages. Seen in passing, not checked: the description shown under Valmanway in the picture reads like a soul's
  ("Creates a bladed vortex..."); to compare with Aria's own text for Valmanway.
- **The third batch done and merged:** lane I's `claude/r6-integration-269128` at **5abd28f** (P 85ae27e and 2583ae2,
  S e30c034 and e8692b9, B 3417783 and 5e6b5a1): **271 unit tests OK and 367/367 emulator checks PASS in one run**
  (lane I, at daa0a18). Merged into `m1/crossing-prototype` as **13eaca7** (the lead: "fix and merge"), code identical
  to the tested tree; `make samus-mode` **030063c7bdba4ce20034932b15cc33488de6c9e2** (VERIFIED: rebuilt in the main
  checkout, the same SHA-1 as lane I's). The 100% go-mode save made here by `tools/gomode_save.py` on that image
  (its check, the menu's nine included, OK; level 30, Death's Sickle, Demon's Mail, Satan's Ring; room 44), `.sav`
  SHA-1 e3db6920f7171d82daee5a46198224b8ca8ee894; both sent to the lead zipped (`build/playtest/`).

### 15.5 The final notes' batch: for the lead, as the lanes report

- **The Giant Bat's easter eggs** (Bat lane, d394787, `m8-soma-souls.md` 52): built from Aria's own rule (measured and
  read): in the bat's flight a new press of B throws the Bat (with Bat), the circling crow (Blue Crow with Red Crow) or
  three fireballs (Flame Demon with Succubus), at UP+B's cost, limit, place and song, with no pose; the bat form goes on.
  No questions.
- **The Omega's weak point** (lane B, a0fa45c, `m8-soma-bosses.md` 14, measured): the torso's box sits 43-91 px up and
  the head and claw hide it most of the time; standing straight swings top out at 28-33 px and landed 0 of 9. For his
  attacks only, its bottom is now 20 px lower: standing hits 8/8 (Rahab's Sword), 8/8 (Short Sword), 7/8 (Rapier), 7/8
  (Lance); Samus unchanged. For the lead:
  - Is **20 px** right (16 px: the Rapier only grazes it and the Lance never reaches; 24 px: crouched swings reach too)?
  - **Reading:** the opening holds for his souls' attacks as well (one rule for all his attacks). Or weapons only?
  - **Reading:** crouched swings still miss it (their tops 15-20 px up). Intended?
  - Seen in passing (INFERRED): a weapon written into his record in a check keeps the castle weapon's attack figure until
    re-equipped; the Omega's Ice weakness doubled the hits seen. A check artefact, not a play fault, as far as known.
- **The mirror's drop** (lane S, b0b6906, `m12-sax-soma.md` 17, measured): its Hippogryph after a double jump rose
  about 216 px, 127-184 px over the screen's top for 55-76 frames, then it fell and swung on arrival; its kick started
  at the screen's top edge with no tell and hit in 7-8 frames. Now: its feet never rise above 40 px under the screen's
  top (its whole body seen; a Hippogryph stops at that line as at a ceiling); no attack until it has been wholly on screen
  for 16 frames; a dive kick or an air swing from above holds still 16 frames in its first pose first (21-24 frames from
  the first still frame to the hit, about twice his own kick's 12-13). For the lead:
  - Keep its **whole body** on screen (as built; it shortens its double jump while he is on the floor), or half?
  - Is the **16-frame tell** right (longer, shorter, or with a flash)?
  - Left as is: when he flies to the ceiling and drops, the camera follows him down faster than it falls and leaves it
    up to 76 px above the screen's top for about 43 frames (it cannot attack until seen for 16 frames). Acceptable, or
    should it not follow him up with its Hippogryph at all?
- **Death's Sickle** (lane W, bda029d, `m8-soma-weapons.md` 19, measured): it is the only heavy weapon with three
  32 x 32 parts on every frame (skull and ribs, shaft, blade); the station drew two and left the blade out on every
  frame. Now every part is drawn (a packed-tile path for frames of more than two parts); equal to the castle's on every
  frame standing, crouched and facing right, on both bases; the mirror's Death's Sickle too (259 of 259 frames). The
  other heavy weapons were compared and were already equal. For the lead:
  - **Valmanway** (class 5, the whip) is still not drawn on the station at all (a known gap); the 100% save holds it.
    Should it be built?
- **The final notes' four pieces merged:** lane I's head ad33d2e (Bat d394787, B a0fa45c, S b0b6906, W bda029d; the
  code of the tested 5990bf9: **271 unit tests OK and 370/370 emulator checks PASS in one run**, lane I) merged into
  `m1/crossing-prototype` as **9a5c92f**; `make samus-mode` **e61c774d1a01ad5a7b6c4bd4acf847e58028e42b** (built in the
  main checkout); its 100% go-mode save made here (check OK), `.sav` e3db6920; both sent to the lead zipped. Valmanway's
  piece (lane W) follows in its own merge.
- **Valmanway** (lane W, 563058a, `m8-soma-weapons.md` 20, read and measured in Aria): a press makes its own weapon
  entity with no attack state, so he keeps standing, walking, crouching and jumping; its picture (16 rows, one 32 x 32
  part, the last four upside down) and box equal the castle's on every frame of nine runs; **it hits twice a swing**
  (rows 2 and 10), not once as the brief said; a press while it is out does nothing; the mirror draws it (174 of 175
  frames equal to Aria's). For the lead:
  - The mirror still swings Valmanway inside an attack state with the Knife's pose and stands still under it, where
    his (and Aria's) Soma keeps moving. Should the mirror's whip leave it free too?
  - On a ladder (a station-only feature) the whip keeps the facing it began with, Aria's rule (INFERRED, not tried).
- **Round 6 complete:** Valmanway (lane W, 563058a) on the final notes' four pieces; lane I's c9a2053, the code of the
  tested 4d7ba0f: **271 unit tests OK and 370/370 emulator checks PASS in one run** (lane I). Merged into
  `m1/crossing-prototype` as **fdb7828** (the lead: "That all sounds good as is, complete the final merge"); `make
  samus-mode` **4e5c1c2c40aeb49c7294481eed57c613c209ccc2** (VERIFIED: rebuilt in the main checkout, the same SHA-1 as
  lane I's); its 100% go-mode save made here (check OK), `.sav` e3db6920; both sent to the lead zipped. The lead's next
  topic: completing the combined randomizer.
