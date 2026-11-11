# Free RAM for the two heroes: page watch (SP-08A, SP-08F, first pass)

Status: first pass, one-hour push, 2026-11-11; independently verified the same day (section 7). Research only; nothing in the build changed. Scripts:
`tools/spikes/ram-watch/watch.py`. Results: `build/ram-watch/` (one JSON per session, `map-aria.json`,
`map-fusion.json`, `map-mars.json`, screenshots under `shots/`).

## 1. Answer first

| Need | Recommendation | Evidence | Confidence |
|---|---|---|---|
| Samus block in Aria, 8 KiB | **0x02030000-0x02031FFF** (the architecture's Samus cache block plus the option (d) buffer) | Pattern-filled and never written in 6 Aria session files (4 distinct routes: a, b, boss, c; a and boss also as zero-watched controls) (new game, walks, pause menu, map, statue save, 11 area loads, 5 boss rooms incl. Creaking Skull fought on screen, a death). The whole of 0x02025500-0x0203FFFF stayed intact (VERIFIED). Independent verification (section 7) added the title, file select and opening cutscene, six more rooms and the pause pages: still intact (VERIFIED) | Good for play. Not covered: cutscenes beyond the first, the ending, Julius mode, the boss-rush and sound test menus, a crossing into Aria (see 4). **Aria's soft reset rewrites all of 0x02025600-0x0203FFFF** (VERIFIED, section 7): nothing here survives it |
| Kernel RAM in Aria 0x0203E000-0x0203EFFF | **Confirmed while Aria plays**, for the same sessions | Intact in every play session (VERIFIED). **Rewritten by Aria's soft reset** (VERIFIED, section 7): state there must be rebuilt after a reset, as in Fusion | Same as above |
| Front end's 0x0203F000 in Aria | Intact while Aria plays (VERIFIED); rewritten by Aria's soft reset (VERIFIED, section 7) | | Same |
| Front end's 0x0203F000 in Fusion | **Not usable while Fusion runs**: it is inside Fusion's SRAM mirror 0x02038000-0x0203FFFF, non-zero and in use (VERIFIED). Fine only if nothing there must outlive Fusion's start-up. The xsound test unit's mailbox 0x0203FF00 lies here (section 7) | | High |
| Fusion unit's slice 0x020334F0 (and the 0x02033000-0x020334FF kernel area) | **Confirmed for what was run**: 0x02033000-0x02033FFF never written in 10 Fusion session files (6 distinct routes: fusion-a, fusion-b, fusion-demo, mars-a, mars-b, mars-demo) on vanilla and MARS, incl. title demos that load rooms in sectors 1-4 (VERIFIED) | Report 01 lists map buffers up to 0x02033FFF; no room we loaded reached them | Medium: large rooms were not targeted |
| Soma block in Fusion | **0x02018000-0x0201AFFF (12 KiB)**, the soma study's candidate, now measured | Never written in all 10 Fusion session files; in vanilla it was still all zero after the intro cutscene, which wrote 0x02010000-0x02017FFF (VERIFIED). Section 7 patterned it on the title and ran file select and the whole intro: intact (VERIFIED). Fusion's code holds no literal pointer into 0x02010801-0x0201AFFF (VERIFIED, ROM literal scan, section 7). No decomp symbol lies in 0x02011000-0x0201AFFF (VERIFIED, `ref/mf` grep) | Medium-low: the area sits just above the cutscene/decompression base 0x02010000, and other in-game cutscenes and the ending were not run (see 4). A Fusion soft reset clears it with all of EWRAM (VERIFIED, section 7) |

If the Soma block need not exceed 4 KiB, 0x02033500-0x02033FFF (2.75 KiB) plus the 0x02033000 kernel slice is
the cleaner fallback: it sits after the BG3 map and before 0x02034000, and nothing wrote it either.

## 2. Method

The tracer (`tools/sram_trace.py`, mGBA 0.10.5, HLE BIOS, no work-RAM watchdog) runs a scripted session. At the
fill moment, every 256-byte page of EWRAM (0x02000000-0x0203FFFF) and IWRAM (0x03000000-0x03007FFF) that is all
zero is either filled with an address-dependent non-zero word pattern ("patterned") or only watched for leaving zero
("zero-watched"). After every script step both RAMs are dumped and compared:

- a patterned page that no longer equals its pattern is **written** (this catches clears to zero too);
- a zero-watched page that is no longer all zero is **written** (a clear to zero is missed);
- a page that was not zero at the fill moment is counted **in use** (conservative: leftovers of a menu or the intro
  count as used).

A page is free in the map only if it was patterned or zero-watched and intact in every valid session of that engine.

**The fill itself changes the game.** Three findings (VERIFIED by comparing with control sessions that fill
nothing, which reach the same frame numbers and screens; but most steps are fixed-length runs, so equal frame numbers
are weak evidence: only the wait steps and the rooms visited can differ. A rerun of fusion-a with the same fill reached
"unpause" 68 frames later than the first run while every page result matched, section 7):

1. Aria: patterning every zero page after the new game breaks the game at once (727 pages rewritten, no control).
   The game reads zero-cleared RAM before writing it (the entity array's free slots are the obvious case, INFERRED).
   Patterning only from 0x02025600 up (above the highest statically referenced EWRAM, architecture 3.3) leaves the
   session identical to the control. Below that, Aria is zero-watched only.
2. Fusion in play: patterning every zero page of both RAMs leaves the session identical to the control (same frame
   at every step, same rooms). So Fusion's in-play numbers are pattern-strength everywhere.
3. Fusion title: patterning at frame 30 or at frame 900 freezes the attract demos; patterning only from 0x02010000
   up does not. The demo sessions are therefore patterned from 0x02010000 (or 0x02020000) and zero-watched below.

What the method can miss: anything the script never reaches (the big one, see 4); a write of zero to a
zero-watched page, which covers all of Aria below 0x02025600, all of Aria's IWRAM and Fusion's title below
0x02010000 (so the Aria IWRAM and low-EWRAM "holes" are weaker than the high ones); a game read that depends on a page
being zero (patterning would change behaviour, but the only test is whether the script's steps still reach their
goals, which a subtle change can pass); a clear to zero of a zero-watched
page; a store of exactly the pattern value (practically impossible); RAM that is written and read inside one step
and restored (impossible for the pattern unless the game copies it back). It also cannot see RAM written only before
the fill moment (the title, the file select, the intro in vanilla Fusion): the hero blocks are filled after the
engine is in play, so this matters only for the kernel areas, which are rebuilt at every entry anyway (architecture
3.4 for Fusion).

## 3. Sessions (all under 16 s wall time; up to five ran at once)

| Session | Image | Fill | What it did |
|---|---|---|---|
| fusion-a, fusion-b (+ control) | vanilla Fusion | all zero pages, in play | new game through the intro, walks in Main Deck rooms 0-0, 0-3, 0-6, pause (map), status screen, unpause; b: energy poked to 1 then 0 and a walk right: **no death** (Fusion does not die from a poked 0); vanilla instead walked into the Navigation-room briefing (map and dialogue, VERIFIED by screenshot) |
| mars-a, mars-b | MARS base (`build/mars-base/fusion-mars.gba`) | same | same route (MARS skips the intro); b: the same death attempt, **no death** (energy 99 on the last screenshot) |
| fusion-demo (control, hi 0x02010000, hi 0x02020000), mars-demo (control) | vanilla, MARS | see 2.3 | 24 000 frames of title attract demos: rooms 0-10, 1-16, 2-55, 3-9, 4-7 with their enemies and tilesets |
| aria-a (+ control) | vanilla Aria | from 0x02025600 | new game, walks, pause menu pages, full map, statue save (room 0:14), area loads 1:0, 2:0, 3:0 |
| aria-b | | | area loads 4:0, 5:0, HP poked to 0: death and the Game Over screen (VERIFIED by screenshot) |
| aria-c | | | area loads 9:0, 10:0, 0:1, 0:5, 1:5, 2:5 |
| aria-boss (+ control) | | | boss rooms 0:10 (Creaking Skull on screen), 1:6, 2:15, 3:19, 4:11 (room table: the lead's Aria knowledge base 6.1); 3:19 and 4:11 did not reach control in time |
| aria-a "full" | | all zero pages | **invalid** (finding 2.1), excluded |

Rooms are entered by Aria's room-change request (the save spike's method), not through doors, so door code ran only
in the walks. Room loads of sectors 6-8 by this method gave a black screen and were dropped.

## 4. Maps (pages never written; build/ram-watch/map-*.json)

**Aria EWRAM** (6 valid sessions): 0x02025500-0x0203FFFF (107 KiB) never written, pattern-strength above 0x02025600.
0x02019400-0x020253FF (48 KiB) also stayed zero, but it is zero-watched only and lies among statically referenced
buffers: do not use. Smaller zero-watched holes below 0x02016000 are noise.
**Aria IWRAM**: 0x03006000-0x03007AFF stayed zero (zero-watched only; stacks start at 0x03007F00). Section 7 found
the title, file select and opening cutscene write 0x03005600-0x03005DFF and 0x03007B00-0x03007CFF on both sides of
it (VERIFIED, zero-watched). Not a
recommendation: report 10's "no reliable free IWRAM" stands until a deeper run.

**Fusion EWRAM** (10 sessions, vanilla and MARS): largest holes 0x02018000-0x0201AFFF (12 KiB),
0x02029F00-0x0202BFFF, 0x02027100-0x02028FFF, 0x0202D100-0x0202EFFF, 0x02030100-0x02031FFF (the tails of the
clipdata and BG0-BG2 map buffers, 8 KiB each), 0x02024F00-0x02025FFF (4.25 KiB), 0x02033000-0x02033FFF (4 KiB).

Two of these holes are known to be false, which shows the coverage limit plainly: 0x02024F00-0x020253FF is the
second haze buffer (`gPreviousHazeValues`, `ref/mf` include/structs/haze.h) and no room we ran uses haze; the buffer
tails are free only because no large room was loaded. **MARS** additionally leaves 0x02001000-0x0200BFFF and
0x02011000-0x02017FFF unwritten because it skips the intro cutscene; vanilla's intro writes them. Not free.

**Fusion IWRAM**: 0x03005800-0x03007CFF never written (pattern-strength in play), inside MARS's declared pool
0x03005630-0x030079FF. The stack bottom moved no lower than 0x03007D00 in these sessions (INFERRED from the map).

## 5. What is still needed before M3 (SP-08K)

- Fusion: a real death (energy pokes do not kill), a cutscene other than the intro and the first briefing (the restricted-lab or an SA-X scene), an elevator ride, a save station,
  a big room (Sector 1's largest), a haze room, a boss (Arachnus) and the ending. These need save states or door
  pokes; the script cannot walk there in a minute.
- Aria: the title, file select and new-game set-up with patterning (patterning there breaks Aria below 0x02025600,
  so only high pages), a cutscene with portraits, Julius mode, the ending, sectors 6-8.
- Both: a crossing round trip with the kernel areas patterned, to watch the engine start-up and resume paths.

## 6. Rerun

    python3 tools/spikes/ram-watch/watch.py aria-a --fill-from ewram=0x02025600,iwram=0x03008000 --tag -hi
    python3 tools/spikes/ram-watch/watch.py fusion-b --tag -full
    python3 tools/spikes/ram-watch/watch.py fusion-demo --fill-from ewram=0x02010000,iwram=0x03008000 --tag -hi
    python3 tools/spikes/ram-watch/watch.py aria-boss --control
    python3 tools/spikes/ram-watch/watch.py merge

Sessions: fusion-a, fusion-b, mars-a, mars-b, fusion-demo, mars-demo, aria-a, aria-b, aria-c, aria-boss.

Verification (section 7), one at a time:

    python3 tools/spikes/ram-watch/verify.py fusion-intro      # also fusion-combat fusion-reset aria-title aria-reset aria-rooms
    python3 tools/spikes/ram-watch/verify.py check
    python3 tools/spikes/ram-watch/litscan.py fusion 0x02010001 0x0201BFFF

## 7. Independent verification (2026-11-11, second agent)

Scripts: `tools/spikes/ram-watch/verify.py` (six new sessions, same `Watch` class, and a `check` of the recommended
ranges) and `tools/spikes/ram-watch/litscan.py` (ROM literal scan). Outputs: `build/verify-ram-watch/`. Everything ran
one session at a time, each under 60 s.

**Re-ran the author's scripts.** fusion-a (all zero pages patterned in play) and aria-boss (patterned from
0x02025600) again: every page result equals the first run (VERIFIED, page-by-page compare). The fusion-a rerun
reached "unpause" at frame 20282 instead of 20214 (and with ok = true): the script is not frame-exact between runs.
The maps (`map-*.json`) match the holes in section 4 (VERIFIED). Session counts: "6 Aria sessions" are 4 routes and
"10 Fusion sessions" are 6 routes (corrected above). Every play session (not the demo sessions) has at least one step that missed its goal
(`walk-left` in all, `unpause` in fusion-a, boss 3:19 and 4:11); the document's tables did not say so.

**Six new sessions in states the first pass did not cover** (all vanilla ROMs):

| Session | Fill | What ran | Recommended ranges |
|---|---|---|---|
| fusion-intro | title, frame 900, patterned from 0x02010000 | file select, the new-file intro cutscene (A pressed throughout, so text may have been skipped), first walk (in play, VERIFIED by mode flags; Samus not visible on the last screenshot) | 0x02018000-0x0201AFFF, 0x02033000-0x02033FFF, IWRAM 0x03006000-0x0300603F intact. The intro wrote 0x02011000-0x02017FFF, 0x02034000-0x020357FF and 0x02036000-0x02037FFF (VERIFIED) |
| fusion-combat | in play, all zero pages | beam presses, crouch, diagonal aim with L/R, walk right. Morph ball did not happen (Samus has none at the start; screenshot shows her standing) | all intact (VERIFIED) |
| fusion-reset | in play, all zero pages | A+B+START+SELECT soft reset | **every** patterned page written, including the Soma block, the kernel slice and 0x03006000 (VERIFIED). Matches `ref/mf` src/softreset.c, which fills all of EWRAM with zero. Nothing in Fusion's EWRAM survives a Fusion soft reset; a game over is ASSUMED to take the same path |
| aria-title | frame 30, patterned from 0x02025600 | title, file select, opening cutscene (A pressed throughout), into control, a walk | 0x02030000-0x0203D2FF, 0x0203E000-0x0203FFFF intact (VERIFIED) |
| aria-reset | in play, from 0x02025600 | statue save; soft reset (A+B held, then START+SELECT added, as cvaos `SoftResetCheck` needs; the Konami logo on the screenshot); title, file select, continue, a walk | **every patterned page 0x02025600-0x0203FFFF rewritten at the reset** (428 pages with 0x02015F00-0x020160FF), so the Samus block, Aria's kernel RAM and the front end's 0x0203F000 do not survive an Aria soft reset (VERIFIED). A separate short session wrote marker words at 0x02030000, 0x0203E000 and 0x0203FF00 in play, reset the same way, and read the whole of 0x02025600-0x0203FFFF as zero 300 frames later (VERIFIED): the reset clears it. Two earlier tries pressed the keys wrongly (map, pause menu) and are overwritten |
| aria-rooms | in play, from 0x02025600 | rooms 3:5, 4:5, 5:5, 9:3, 10:3 entered (1:10 not reached), walks with attacks, pause-menu pages (did not return to control) | intact (VERIFIED) |

So the "never written while playing" claims hold in every new play session. They do not hold across a soft reset
in either engine (both rewrite every recommended range). The new evidence does not reach the
cases that matter most: another in-game Fusion cutscene, the ending, an elevator, a save station, a large room, a
haze room, Aria's soft reset, Julius mode, and a crossing.

**ROM literal scan** (`litscan.py`, an independent method). Fusion code (below 0x080AC000) holds no 32-bit literal
pointing into 0x02010801-0x0201AFFF; the only ones near are 0x02010000 (5), 0x02010800 (1, in undecompiled
`asm/disasm_0x080930C0.s`) and 0x0201B000-0x0201B780 (animated graphics). The undecompiled routine decompresses to
0x02010000 data whose LZ77 header says 0x1000 bytes (VERIFIED, header read at run time). Aria code (taken as below 0x08100000, ASSUMED to be the code's extent) holds no literal pointer into 0x02025600-0x0203FFFF; the few matches are instruction pairs or byte
constants such as 0x02030405 (VERIFIED by disassembly). Neither scan sees addresses computed from a base plus an
offset.

**Test units that claim RAM** (grep of `src/kernel/testhooks/*/`, today's state):

| Unit | Engine | RAM it uses | Collides with |
|---|---|---|---|
| samus-proto (and `samus-moves`, a copy whose unit.json also says name "samus-proto") | Aria | EWRAM 0x02030000-0x0203562F (Aria's IWRAM copy), 0x02035800-0x0203AE2F (Samus's IWRAM), 0x0203B000-0x0203B0FF (control), 0x0203B100-0x0203D0FF (zero clip), 0x0203D200+ (zero tables, size ASSUMED under 0x400); swaps IWRAM 0x03000000-0x0300562F | No game write measured in any range (VERIFIED). Uses about 53 KiB, not the 8 KiB recommended in section 1, and puts Aria's copy where architecture 3.3 puts the Samus cache block. The two folders claim the same unit name |
| samus-dummy | Aria | EWRAM 0x0203F810-0x0203F81B; writes the game's 0x03001A50 and 0x02013266 by design | The front end's 0x0203F000 area and architecture's spike debug RAM 0x0203F800-0x0203FA8F (by address; no game write) |
| samus-hud | Aria | EWRAM 0x0203FF00-0x0203FF0F | **xsound** (same command byte, different meaning; neither unit names the other as incompatible) |
| xsound | both | EWRAM 0x0203FF00-0x0203FF8F | samus-hud; and **Fusion's SRAM mirror**: in Fusion play 0x0203FF00-0x0203FF1F read 0xFF with blank SRAM (VERIFIED). The magic byte at +12 guards it, but real save data there could match it (INFERRED), and then its status writes land in the mirror. Its comment "only the kernel front end uses" this area is wrong for Fusion |
| front-probe, save-probe, hero-rec | both | IWRAM 0x03007FE0-0x03007FEF | each other (declared) and samus-gfx, soma-hud |
| samus-gfx | Aria | IWRAM 0x03007FE0-0x03007FE2; writes Aria's OBJ slot table 0x02012FF0 and OAM by design | hero-rec and soma-hud share the mailbox; not declared |
| soma-hud | Fusion | IWRAM 0x03007FE0, 0x03007FE2-0x03007FE5 | front-probe (declared); save-probe, hero-rec, samus-gfx (not declared) |
| soma-proto | Fusion | IWRAM 0x03006000-0x0300603F | Never written by vanilla Fusion in any session (VERIFIED); inside MARS's declared pool 0x03005630-0x030079FF (declared by the unit); cleared by a soft reset |

Fusion's IWRAM hole 0x03005800-0x03007CFF also held through the intro (zero-watched) and in fusion-combat (patterned)
(VERIFIED). The mailbox 0x03007FE0-0x03007FEF read zero in Fusion on the title and in play (VERIFIED) and is above the
IRQ stack; no unit uses the Soma block 0x02018000-0x0201AFFF or the Fusion kernel slice.

**What I changed above:** session counts, the soft-reset results for both engines, the weak-evidence note on frame equality, the zero-watch and read-before-
write limits in section 2, the Aria IWRAM bounds, the intro and soft-reset results in section 1. **Still unproven:**
everything in section 5; whether either game reads (not writes) these ranges in states not visited; an engine start
at a crossing (INFERRED from the two soft resets: both engines' start-up clears these ranges, so the kernel must
hold anything that must survive in SRAM or rebuild it, unless the crossing path skips that clear); a game over in
either engine.
