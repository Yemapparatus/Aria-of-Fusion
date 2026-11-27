# M7: the lead's sixth play report, taken up (2026-11-16)

The lead played the Samus playtest mode (`make samus-mode`, `m7-samus-mode.md`) up to Graham and reported in
`00-lead-directives.md` (its section of 2026-11-16, with the answers of the same day). The lead's instruction for the
list: "Finish that full testing list and report back. If you have questions, use your best judgement. Try to keep it
lean". Each item below says what was measured, what was changed, and the check that judges it (and the mutation the
check fails on).

## 1. Her damage: beams x 2, missiles x 1/2

**Decided by the lead.** Until now one scale, `SHOT_S` 3, turned every hit's Fusion (MARS) damage into the attack
Aria's own damage step receives (`m5-samus-castle.md` 7). `weapons.c` `shot_attack` now gives beams (types 0-9, the
charged ones, and the flare, 15) x 6 and missiles (10-14, and the diffusion flake, 18) x 3/2; bombs, power bombs and
contact keep x 3. What doubles or halves is the attack; Aria's step takes the enemy's defence off it as for Soma, so
against an enemy with defence the damage moves by a little more than the factor (INFERRED from the step's formula).

Check `samus-damage-mars-demo`, extended: after the beam hits, she is given missiles, arms them (R) and hits a zombie
of 00-03. VERIFIED (2026-11-16): her beam (MARS beam damage 5) handed over 30, her missile (MARS 45) 67, and Aria
drew 66 against defence 1, its own step's figure. Mutation `scale` (`SM_MUT_DAMAGE_SCALE_ONE`, one x 3 for
everything): beam 15 and missile 135, both judgments fail.

## 2. The departure: the ship pulling out, without the station

**The lead:** "The cutscene video shows the station crashing when I prefered the beginning when the ship pulls out".
The ending's first scene (mf `ending_cutscene.c`, `EndingBslCrashing`) starts the station falling on its first frame
and strikes SR388 (sub-stage 2) about 210 frames in, while the close-up ship waits 240 frames before it pulls out
(read; measured: the impact at 213 frames into sub-stage 1). So no cut of the scene shows the ship without the
station. **Best judgement taken:** the station's three sprites (types 1-3: the station, its re-entry plasma, its
debris) are ended on every frame, the two ships fly out over the planet alone (the small one from about 150 frames,
the close-up one from 240), and the hand-over follows the frame the second ship has left (about 5.5 s of scene).
`src/fusion/crossing.c` `fusion_mode_depart_frame`. VERIFIED by pictures (`tools/spikes/samus-mode/departure.py`,
build/samus-mode-departure/): at 160 frames the small ship, at 260 the close-up ship, at 300 the planet alone; no
station in any. Measured on the way: a sprite whose type alone is cleared is still run and drawn; the scene's loops go
by the live bit (+0x18 bit 0), so both are cleared.

Check `samus-mode`, departure judged anew: at least 250 frames of the leaving sub-stage, no station sprite (types 1-3,
or any live entry but the ships) on any frame after the scene's set-up, no impact, the hand-over within 20 frames of
both ships gone. VERIFIED: 323 frames, 0 station frames, no impact, hand-over 20 frames after. Mutation `station`
(`FUSION_MUT_KEEP_STATION`, the cut of 2026-11-15): 225 station frames and the impact, fails.

## 3. The waterfall before the Forbidden Area needs the Gravity Suit

**Decided by the lead.** The way into the Forbidden Area runs 07-33 (bottom right) -> 07-27 -> 10-07. In 07-33 the
falling water above the pool throws Aria's own hero back unless he rushes (Devil, Curly, Manticore). Measured
(`tools/spikes/samus-mode/roomwalk.py`): Soma walking RIGHT from x 300 is thrown back at x 345 (his slot's state 14,
about 26 frames at 3 then 2 px a frame); Samus walked through. Read (cvaos): Aria does it with its zone object
(special 0x0C, `Object0CUpdate`): the entity's +0x30 picks a list of zones in the ROM table at 0x085261FC (16 bytes
each: kind, then x, y, w, h at +8..+0x0E), and the player's position inside a zone calls the kind's handler. Kind 2
(`sub_08050510`, a hit request from the zone's side) is the push, and the only kind-2 zone in the castle is 07-33's,
x 344-392, y 1088-1232 (read from the ROM). The handler acts only on a slot carrying Soma's own movement flags
(+0x10 bit 22, or 0x02013260 bit 9), which hers does not (measured).

`src/samus/samus.c` `waterfall_check` asks the same question: without the Gravity Suit, her position inside a kind-2
zone of the room's zone object gives her Fusion's own knock-back (`SPOSE_KNOCKBACK_REQUEST`: thrown away from where
she faces, no energy taken). With the suit she walks through. The rule follows Aria's data, not a room number.
RAM: EWRAM 0x0203F698-0x0203F69F (`m3-heroes.md` 6).

Check `samus-waterfall-mars-demo` (new): Soma thrown back (state 14, never past x 352), Samus without suits thrown
back (a throw counted, never past x 352, at least 10 px back), Samus with the Gravity Suit into the zone (x 376, no
throw). VERIFIED (2026-11-16): Soma's furthest 345, hers 344 then back to 314, with Gravity 376. Mutation `none`
(`SM_MUT_NO_WATERFALL`): she walks to 376 without the suit; fails.

## 4. What she could not touch: objects and parts with no HP

**The lead:** "Big Golem has broken hit boxes, he doesn't shield and is really hard to hit", "Graham is still
intangible", "The chests containing treasure and rippers are intangible", "The wrecking balls that break walls are
intangible". Read and measured: her hit pass took only entity slots 0x1B-0x48 with HP > 0. Aria's own collision step
(cvaos sub_080421AC) calls an entity's +0x80 hit handler whenever the player's attack reaches it and its +0x72 bit 2
is clear, HP or none. Big Golem (03-19) is a body with 1200 HP and ten parts with no HP and a handler (cvaos
sub_080AD00C) answering for him (measured: slots 0x1D-0x2A, +0x72 1 where they can be hit, 7 where not).

`weapons.c` `enemy_box`: an entity with no HP is reached too when it has a hit handler, is not an Aria enemy by its
own id (a dying enemy keeps its handler and its id's update), and is not a breakable `candles.c` answers for (large
candles, torches, walls); its own handler then decides, as for Soma's weapon. Counter WPN+0x94 (hits on such).

Check `samus-parts-mars-demo` (new): 150 frames of her beam at Big Golem. VERIFIED (2026-11-16): 58 hits, all on
parts, his HP 1200 -> 213. Mutation `hp` (`SM_MUT_HP_ONLY`, the rule of before): 2 hits, 1200 -> 1158, fails.
Not verified: whether his guard now stops her shots as it stops Soma's (the lead's "he doesn't shield").

**Not repaired by it, measured:**
- The **wrecking balls** (special object 0x13 in 09-18 and 08-09): the ball is a child entity in slot 0x53 (outside
  the slots her pass walks) with **no** hit handler; its update (cvaos sub_0805170C) calls the collision step itself
  and swings when bit 1 of the answer says the player's attack reached it, pushing away from the player. Her shots are
  not Aria's attack, so it needs its own answer (as `candles.c` gives candles). Not built.
- **The chests:** not found. Big candles and coffins (special 0x0E, e.g. 07-55's coffin) break under her fire
  (measured); the Mimic-type chests (enemy 0x60 in 03-16, 10-06, 11-05, 11-25) have HP and take her hits (measured in
  10-06: HP 100 to -12, Aria named it "Mimic"). The room of the lead's intangible chests is needed.
- **Graham** (09-04): Aria's room request put her in his room held by the scene before the fight (Aria's hold 4),
  so his fight was not reached here. Not measured.

## 5. The Study's back-dash puzzle, open for her

**The lead:** "The backdash puzzle in study is impossible with Samus", then "Simply open the puzzle for her". The
puzzle is 02-18's head (special object 0x37). Read (cvaos `Object37Update`, `sub_0805AA94`): its cells are solid
while it is shut; it opens (state +0x0B 0 -> 1, sound 0x113, the cells cleared once its +0x18 has risen past 0x2FFF)
when the hero is more than 48 px away with slot 0's +0x58 bit 6 set (facing left), and shuts again when the hero is
more than 48 px away facing right. Soma passes it by back-dashing towards it, facing away; she has no such move.

`samus.c` `puzzle_check`: while she plays, the head's update is wrapped (`sm_obj37_wrap`): for the length of its own
update slot 0 is shown facing left, so it opens as she comes and never shuts on her; the bit is put back at once.

Check `samus-puzzle-mars-demo` (new): Soma walking RIGHT from x 100 is stopped at 199 (the yardstick); she walks
through into 02-11. VERIFIED (2026-11-16). Mutation `shut` (`SM_MUT_PUZZLE_SHUT`): she is stopped at 200; fails.

## 6. The Study's pushable crate

**The lead:** "The pushable box puzzle in study is intangible". The crate in 02-10 (made by special object 0x01; its
update cvaos `sub_08033370`, read) moves itself half a pixel a frame by its push bits (+0x18 bit 0 left, bit 1 right,
cleared at the end of every update) and stops at walls, steps and a crate on top. What holds Aria's hero against it is
his own code; her bridge never knew it was there (she walked through and it never moved), and its own side test never
set its bits for her (measured: the same positions as Soma's, bits never set).

`samus.c` `crate_snapshot` / `crate_at`: once a frame the crates (at most two, slots 0x49 on) are found; a crate is a
solid 32 x 32 block in her bridge's answers (sides and top); while she holds a direction against its side (her middle
within 41 px of its middle, her feet within 30 px above its floor) the push bit is set before its update runs, and it
moves itself with its own sound and stops. The 41 px are the crate's own 25 and Fusion's 16: her side stops on
Fusion's 16 px block grid (mf `SamusCheckWalkingSidesCollision`), so she stands up to 16 px short of a crate that has
moved off a grid line (measured: 25 px apart, stuck, with the crate's own 25). Visible: she follows it in steps.

Check `samus-crate-mars-demo` (new): 120 frames of RIGHT from x 190. VERIFIED (2026-11-16): the crate 224 -> 284,
she never past its edge (Soma's own push in the same walk: 53 px). Mutation `air` (`SM_MUT_CRATE_AIR`): she walks
through it (43 frames past its edge), fails. RAM: EWRAM 0x0203F7EE-0x0203F7EF, the crates' slots.

## 7. The Arena's elevator

**The lead:** "The Arena elevator is intangible, results in a softlock without flight". 08-05 is a three-screen
shaft; its elevator (special object 0x17, cvaos `Object17Update`, read) waits at the top and moves one floor (256 px)
when the player's keys hold UP or DOWN for three frames while the hero is on it (it then holds the player's input,
SetPlayerInput). It is not one of the objects that register in Aria's standable list; Aria's hero is held on its floor
by his own code (measured: the object at y 128, his feet at 159), so she fell through it to the shaft's bottom.

`samus.c` `plats_snapshot`: the elevator's floor joins her standable boxes (48 px wide, top at the object's y + 32),
and the entity is named as the one she stands on, as for Aria's own standables. The keys are hers already (she reads
Aria's player keys), so she rides it.

Check `samus-elevator-mars-demo` (new): on it at the top, DOWN, then UP. VERIFIED (2026-11-16): her feet at 159, then
415 (floor 1), then 159 again, as Soma's own ride (measured the same way: 159 -> 415). Mutation `air`
(`SM_MUT_ELEVATOR_AIR`): she falls to 703, the shaft's bottom; fails.

## 8. Her hurtbox no larger than Soma's

**The lead:** "Samus is too big in ball form to dodge Death or Balore. Can we shrink the hittable size of Samus's
hurtbox to the same as Soma's", and the Reading confirmed: in every pose, and in the ball no larger than his crouching
box. What Aria's enemies hit is the player hurtbox Aria's own routine (cvaos `sub_08042584`) lays out from slot 0's
entry of the hitbox table (0x03001A58 + 8 x +0x73, its +4: offsets from the feet, width, height). Soma's animation
writes that entry; it does not run while she plays. Measured in 00-03: her box was Soma's standing box, 12 x 28, in
every pose, the ball included; his crouching box is 12 x 14.

`samus.c` `her_hurtbox`: before Aria's routine runs, the entry is set for her pose: crouched or in the ball (Fusion's
crouching poses, morphing to the ball's mid-air, the ball's hurt, knock-back, pull-in and frozen poses) Soma's
crouching box as measured on him (x -5, y -16, 12 x 14), every other pose his standing box (x -6, y -32, 12 x 28).

Check `samus-hurtbox-mars-demo` (new): Soma standing and crouching (the yardstick), she standing, crouching and in the
ball. VERIFIED (2026-11-16): Soma 12 x 28 and 12 x 14; she 12 x 28, 12 x 14 (pose 7) and 12 x 14 (pose 0x0D). Mutation
`stand` (`SM_MUT_HURTBOX_STAND`): 12 x 28 crouched and in the ball; fails. Not measured: Death's and Balore's attacks
against the ball themselves.

## 9. Not done, and what was found

| Item | State | Found (VERIFIED by reading or measuring unless marked) | Next |
|---|---|---|---|
| Wrecking balls (Top Floor 09-18, Arena 08-09) | built, section 11 | | |
| Chests "containing treasure and rippers" | built, section 12 | | |
| Graham | the lead: the hitbox repair is enough | Aria's room request puts her in 09-04 held by the scene before his fight (Aria's hold 4); his fight was not reached here. The objects-and-parts change (4) may be what he needed (his "hurtable only as the fight starts" fits a body that hands its box to parts), INFERRED. | play, or a way into his fight for a check |
| True ending (Flame Demon, Giant Bat, Succubus equipped) | the lead: nothing more to build; the Giant Bat soul now comes with the Screw Attack (`m7-samus-pickups.md` 7) | Her pause menu equips souls in Aria's own slots, so Aria's own test sees them (INFERRED, not run). Open: whether `scene_check` (no story scenes while she plays) removes the scene the true ending needs after Graham. | after Graham |
| Chronomage (Galamoth's gate) | built, section 10 | | |
| Legion not spawning; the floor before it | built, section 13 | | |
| The Arena's bottom challenge room | built in part, section 14 | | |
| No save after a warp | built, section 16 | | |
| Sound under the Space Jump | not built | The lead: "a constant highish pitched scratch behind the normal space jump sound". Measured in 00-03 with the Screw Attack: her spin (pose 0x1E) asks for Fusion's sound 0x70 about once every 10 frames (not every frame), and it plays on Aria's five-track effect player, as every sound of more than one track does (`sound.c`); the scratch is INFERRED to be one of its tracks as Aria's driver plays it (a PSG voice, ASSUMED). Not found by ear. | play 0x70 with one track at a time for the lead to hear |
| Major pickup jingle cut short | disregarded by the lead | | |

## 10. Chronomage: his rewind takes her, and her ice holds him

**The lead:** "When Chronomage sees you, he instantly reverses time to when you're not in the hall anymore ... Maybe
freezing him could work though? that could be cool" (2026-11-15), then "Yes" (build it). Chronomage is enemy 0x28,
only in 04-02 at x 256, the hallway between 04-04 and 04-01 (04-00 beyond: the Dainslef's place, her Ice Missiles).
Read (cvaos `EnemyChronomageUpdate`, `sub_080B6D68`, `sub_080B6DEC`): when the hero comes within 111 px he winds up
(animations, sound 0xEC, about 60 frames), then, unless Aria's ability bits (0x02013396) hold bit 5 (Galamoth's) or the
time-stop word (0x020004BE) is set, he calls TeleportPlayer back to 04-04. He keeps +0x72 bit 2: out of the player's
reach. Measured (`roomwalk.py`): the rewind takes her as it takes Soma (her ability bits are 0: in the playtest mode
Galamoth's canister is her Ice Beam); earlier she seemed to pass only because the Speed Booster carried her out of the
room first. The earlier spike's "Chronomage" (enemy 0x37) was Gremlin.

`weapons.c` `chronomage`: her pass reaches him despite his bit, and only a freezing shot does anything there: it
freezes him with no hit (his update is held while frozen, `freeze.c`, so he cannot wind up or rewind); other shots go
through as before. Frozen, he is a solid block (Fusion's rule for frozen sprites): she jumps over him. A freeze lasts
240 frames (`m7-samus-freeze.md`).

Check `samus-chrono-mars-demo` (new), from 04-04 towards 04-01, her Speed Booster taken off: R walks on and is rewound
to 04-04; F fires three ice shots from x 420, walks to him and jumps. VERIFIED (2026-11-16): R rewound (rooms 04-04,
04-02, 04-04); F one freeze, no rewind, 04-01 reached. Mutation `immune` (`SM_MUT_CHRONO_IMMUNE`): F rewound; fails.

## 11. The wrecking balls

**The lead:** "build it". A wrecking ball (special object 0x13: 09-18 and 08-09) is a chain of child entities and a
ball (cvaos `sub_0805170C`, read; a slot from 0x49 on, no hit handler) whose parent holds the swing (+0x48 the angle,
+0x50 its speed). While the hero is within 80 px across and 128 px up or down of it, the ball asks Aria's collision
step whether the player's attack reached it; on a hit, with the hero not above it, it makes a spark, plays sound 0x69
and pushes the swing (+0x300 to the speed when the hero strikes it from the side it is swinging back to, facing it;
-0x60 otherwise; the angle cut to 16 bits). The ball then breaks the wall (special object 9) beside it.

`candles.c` `balls` / `ball_hit`: the same for a ball one of her shots (or her blast, or her body in a damaging pose)
reaches, once per source while it stays in the ball's box (the walls' rule), with her as the hero (slot 0 follows
her, her facing included). RAM: EWRAM 0x0203F68C-0x0203F68F, the sources already counted.

Check `samus-balls-mars-demo` (new): 09-18, her beam tapped at the ball for 300 frames. VERIFIED (2026-11-16): the
swing moves and the wall at x 144 is broken (about 160 frames). Mutation `none` (`SM_MUT_NO_BALLS`): the ball still,
the wall standing; fails. Not measured: the Arena's ball (08-09), the same object.

## 12. The Forbidden Area's chests

**The lead:** "In the bottom of Forbidden Area. There's a long hallway with treasure chests, then in the next room
there's a chest containing a bunch of Rippers": special object 0x18, two in 10-10 (x 1152 and 1408) and one in 10-11
(x 64, its +0x30 set). Read (cvaos `Object18Create`, `Object18Update`): the chest asks Aria's collision step about
itself and opens on a player's attack (the answer's bits 1-4): with +0x30 set it lets out its Rippers
(`sub_0805379C`), otherwise it spills its coins. The collision step (`sub_080421AC`, `sub_08041BDC`) tests the
player's attack rectangle (IWRAM 0x03001A48, filled by Soma's swing) against the entity's box, gated by the player's
attack kind (slot 0 +0x70, more than 1) and +0x72 bit 1, and keeps the kind at the entity's +0x74 so one swing opens it
once.

`candles.c` `chests` / `sm_chest_wrap`: while she plays a chest's update is wrapped; when one of her sources reaches
its box (once per source) the chest is marked, and its next update runs with a stand-in attack for its own length:
the rectangle laid over the chest's own box, the kind 2 (no counter of Aria's kept for it), bit 1 clear; everything is
put back after. The chest opens by its own code: coins, Rippers, sound. Nothing else in the room sees the stand-in.
RAM: EWRAM 0x0203DC20-0x0203DC27 (the slot marked, chests opened, the sources counted).

Check `samus-chests-mars-demo` (new): 10-10 and 10-11, her beam tapped at a chest for 120 frames. VERIFIED
(2026-11-16): the treasure chest opened (coins, by picture), the Ripper chest opened and let out 9 Rippers. Mutation
`shut` (`SM_MUT_CHEST_SHUT`): nothing opens; fails.

## 13. The floor before Legion, and Legion

**The lead:** "The room right before Legion has a floor issue where Samus clips into it", "Legion doesn't spawn and
results in a softlock", then "Fix them". 07-36 (before Legion's 07-37) has a dip whose floor is at y 168, 8 px off
Fusion's 16 px grid (Aria's live cells, read through the emulator: slopes down into it, solid from row 168). Soma walks
it at y 167. She walked off the slope into it at 175: Fusion's step-down put her feet on its grid at 176, inside the
floor, and her floor snap (`stair_snap`, `aria_surface`, SNAP_UP 8 px) could not reach out (the surface found: none),
so she walked the dip 8 px deep and could not climb its far side (stopped at x 168): the softlock. Legion itself
spawns for her once she gets through (measured below).

`samus.c` `aria_surface`: when the pixel of her feet is itself inside the floor she is embedded, not at a step, and the
surface is looked for up to 16 px (SNAP_OUT), half a block more than SNAP_UP.

Check `samus-legion-mars-demo` (new): Soma and she walk 07-36 from x 20 into 07-37. VERIFIED (2026-11-16): her feet in
the dip at 167, Soma's at 167; Aria's boss bit set in 07-37 for both (Legion's fight begins). Mutation `shallow`
(`SM_MUT_SNAP_SHALLOW`): she walks the dip at 175 and never reaches Legion; fails.

## 14. The Arena's bottom challenge room

**The lead:** "The bottom challenge room of arena doesn't function", then "Fix them". 08-11 is a corridor of twelve
Beam Skeletons with a platform at its start (special object 0x22, cvaos `Object22Update`, `sub_080568F4`, read; one of
Aria's standables). It waits until the word at 0x02013190 (the standable the hero stands on) has named it for 60
frames in a row, sinking 1 px while it is stood on; then it rides, and in its next state the d-pad sends it off
(sound 0x15B, 6 px a frame). Measured: under her it never started. Her window for "standing on it" (feet from one
pixel above its top) lost her on every other frame as it sank, so the count never reached 60 (her feet 155 and 156 by
turns, the word set on every other frame); and once it rode, nothing carried her sideways (it left her standing in the
air).

`samus.c`: one pixel more above a standable's top counts as standing on it (`PLAT_SAG`), and a standable she stands on
carries her by its own x speed (+0x48, through the gear floor's accumulator, in `spike_check`).

Check `samus-ride-mars-demo` (new): she is put on it and holds nothing for 160 frames. VERIFIED (2026-11-16): it
leaves its waiting state and carries her from x 64 to 189. Mutation `sag` (`SM_MUT_PLAT_NO_SAG`): it never starts; she
stays at 64; fails. **Not verified:** the ride after it (the d-pad's launches) against Aria's own hero: Aria's room
request never put Soma on it (he lands beside it), so there is no yardstick; with her, RIGHT also walks her, and she
walked off it in the one run tried.

### 7.1 The elevator again (the lead's playtest notes)

**The lead:** "Not quite. The elevator floor is tangible now, but there are still gaps on the left and right sides that
Samus can fall through. In addition, her up or down input doesn't cause the elevator to move like it should." The shaft
is open from x 64 to 175 (Aria's live cells, read through the emulator); her floor was 48 px (x 96-144), so she fell
between it and the shaft's sides. Her floor is now the shaft's width (`ELEV_HALF` 56 about the object's x 120). On the
keys: the object answers UP or DOWN only while the hero is within 32 px of its middle and idle (`sub_08068AD4` about
the hero, `sub_08021304`: slot 0 state 0, not moving faster than half a pixel a frame). Measured, the same for both:
from x 92 and 150 DOWN sends it down for her; from x 70 and 170 it does nothing, for her and for Soma alike. So the
keys follow Aria's own rule; standing on the gaps' side of the floor is the likely reason it did not answer the lead.
**Reading:** not confirmed by the lead.

`samus-elevator-mars-demo` also stands her near both ends (x 82, 158): VERIFIED at 159 both. Mutation `narrow`
(`SM_MUT_ELEV_NARROW`, the 48 px floor): she falls at both ends (290, 336); fails.

## 15. Keeping her update as fast as before

The repairs above each walked the room's entity slots every frame (the waterfall's zone object, the Study's head, the
elevator, the crates, the wrecking balls, the chests), and the hit pass took objects with no HP. `samus-speed-mars-demo`
caught it: firing every 4 frames in 00-00 her update took 89.7 scanlines (at most 84 wanted) and the hit pass 10.8 (at
most 6.5), and with a beam every 15 frames Aria ran at 74.2 % of frames (at least 88 wanted). Now `samus.c`
`kinds_scan` walks the slots once when the room changes and every 16 frames after, noting which of those objects the
room holds (EWRAM 0x0203DC28-0x0203DC2B), and each repair asks the slots only in a room that has its object; and the hit
pass leaves out an object with no HP that Aria marks out of the player's reach (+0x72 bit 2). VERIFIED (2026-11-16):
`samus-speed-mars-demo` passes again.

`samus-damage-mars-demo` (section 1) also failed in the full run: with her beams doubled the zombies of 00-03 died to
its hits and dropped souls, and its later steps found nothing to hit (differently from run to run, measured with each
new repair switched off in turn: not one of them). The check now keeps every live enemy's HP up while it fires, as
`samus-weapons` does (`b81c549`).

## 16. Saving after a warp

**The lead:** "Can't save after using warp - suspend fixes it". Measured (`tools/spikes/samus-mode/warp.py`: 01-12
visited, then the warp map from 00-01, LEFT, A, to 01-12): after the warp slot 0's state byte (+0x0A) is 0x11, the
state of the warp's arrival, and it stays so. Soma's own update brings him back to state 0 once such a state has run
its course; hers rewrites slot 0's position, never that byte. Aria's objects that wait for an idle hero ask
`sub_08021304` (state 0, not moving faster than half a pixel a frame, +0x10 & 0x30000120 clear): the save statue
(`Object1CUpdate`) never offered its save, and the suspend's reboot cleared the byte. The Arena's elevator asks the
same; **INFERRED:** a forced state left on her this way is a likely reason it did not answer the lead's UP or DOWN
(section 7.1), not reproduced.

`samus.c` `idle_state`: while she is in play with nothing holding her (Aria's state 1, the hold byte 0x0200001B
clear: no scene, menu, ride or room change) slot 0's state byte is put back to 0; she has no Aria states of her own.

Check `samus-warp-mars-demo` (new): the warp, then a statue save in 00-14. VERIFIED (2026-11-16): the warp map
(Aria's state 7), 01-12 reached, the state byte 0 after 120 frames, and the save wrote the chip. Mutation `keep`
(`SM_MUT_KEEP_STATE`): the byte stays 0x11 and the statue writes nothing (the lead's report reproduced); fails.

## 17. Legion's intro (the lead's testing notes)

**The lead:** "Legion floor dip is good, but the boss still refuses to spawn." Measured
(`tools/spikes/samus-mode/`-style runs, both heroes into 07-37 from 07-36): Legion's intro holds the hero (Aria's hold
byte 8), walks him in with forced RIGHT keys (she walks too: she reads Aria's player keys), then pans the camera up to
the corpse ball and back before Legion stirs and the hold lets go. For Soma the camera's y went 304 -> 203 and back,
and the fight began; for her it stayed at 303 and the intro waited for ever. Read (cvaos `sub_0800ED24`, and the hero's
own follow in `code_0800F1FC.c`): Aria's hero scrolls the room through `sub_0800ED24(0, dx, dy)`, which scrolls, moves
the entities and streams the room only while the camera lock byte (gEwramData + 0x427) is not above its priority 0, with
the hero's own offsets (gEwramData + 0x13214 / + 0x13216: 120 and 111). Her update called the scroll, the entities' move
and the stream directly, past the lock, so it took the camera back from the intro every frame.

`samus.c`: her scroll is `sub_0800ED24(0, ...)` with Aria's offsets (her vertical offset was 112, now Aria's 111).

`samus-legion-mars-demo` now judges the intro to its end: the boss bit, the intro's hold (8), and the hold let go.
VERIFIED (2026-11-16): Soma held at 454, freed at 1196; she held at 372, freed at 1068. Mutation `camera`
(`SM_MUT_CAMERA_DIRECT`, the scroll of before): she is never freed (the lead's report); fails.

## 18. Spikes in a ceiling

**The lead:** "Arena challenge room is good, but there are some spikes on the ceilling that don't seem to have a
hitbox." 08-11's ceiling holds spike cells facing down (type 1, Aria's live cells: row y 72 at x 384-415 and 736-767,
air below). Her spike check (`samus.c` `spike_check`) asked only the cells at and under her feet, and returned at
once when they held no floor effect. Now the cell just above her head (her y plus Fusion's drawDistanceTop,
gSamusData +0x26: -30 px standing, measured) is asked first, and while she is in the air and not already hurt or
thrown, a spike there hurts her as one under her feet does (Aria's own DamagePlayer, the same timer). The first
build took it on every frame: in `samus-spikes-mars-demo`'s spike room a floor spike's knock-back lifted her head
into the spikes above and its third placement found her elsewhere (measured, the check failed; it passes with the
rule above). Counter EWRAM 0x0203DC2C (frames a ceiling spike was taken).

Check `samus-ceiling-mars-demo` (new): dropped in just under the ceiling at x 200 (no spikes) and at x 396 (spikes).
VERIFIED (2026-11-16): nothing at 200; at 396 a hit and Fusion's knock-back. Mutation `none`
(`SM_MUT_NO_CEILING_SPIKES`): no hit; fails.

## 19. The scratch behind her Space Jump (two listening trials)

**The lead:** "It's just sorta a constant highish pitched scratch behind the normal space jump sound". What was
measured (`tools/spikes/samus-mode/spinsound.py`, MARS demo image, Screw Attack on):

- In the air her spin asks for Fusion's sound 0x70 (the Screw Attack's) once and again every 16 frames. VERIFIED
  (her sound ring, measured).
- 0x70 is two tracks in Fusion's own data (mf `track_112`): a one-shot (voice 48) and a buzz (voice 49, a sample with
  its loop flag, bent upwards while it plays). VERIFIED (read). The buzz is part of the native sound, not something
  the port adds.
- Both engines mix at 10512 Hz and bend pitch the same way; while she spins none of her channels is taken by an Aria
  sound. VERIFIED (both engines' sound info read, Aria's channels listed every 12 frames).
- The one difference found: Aria's mixer runs its reverb (SoundInfo +5: 25, measured) on every sample channel, hers
  among them; Fusion's engine has none (mf `gMusicInfo.reverb` unused, read). That a reverb on a looping, rising buzz
  is the scratch the lead hears is INFERRED, not heard.

So two trial images were built for the lead to listen to, each with one switch in `sound.c` (built only with
`--define`; the normal image is unchanged, VERIFIED: SHA-1 3ee4d343 before and after):

| image (`build/samus-mode/`) | switch | what changes | VERIFIED |
|---|---|---|---|
| `aria-of-fusion-samus-mode-try-nobuzz.gba` | `SM_SND_TRY_NOBUZZ` | 0x70 plays its first track only: no buzz | no channel plays the buzz's sample during the spin |
| `aria-of-fusion-samus-mode-try-noreverb.gba` | `SM_SND_TRY_NOREVERB` | while one of her five-track sounds plays, Aria's reverb is held at 0 (EWRAM 0x0203DC2E keeps the value) | reverb 0 during the spin, 25 again within 12 frames after |

Built as `python3 tools/build_combined.py <make samus-mode's arguments> --define SM_SND_TRY_NOBUZZ=1 --out-dir
build/samus-mode-try-nobuzz` (and the same for NOREVERB), then copied under the names above. The reverb is the
mixer's own and covers everything it mixes, so in the noreverb trial Aria's music is also dry while she spins
(INFERRED from Aria's driver mixing all channels into one buffer). The fix that follows depends on what the lead
hears: no buzz (cut the second track, or play it lower), no reverb (keep the trial's rule), or neither (measure again
against the native game).

**The lead's answer:** "neither". The two switches are gone from `sound.c` with the fix of section 20, and the trial
images with them (EWRAM 0x0203DC2E is free again).

## 20. The scratch, found: her Space Jump's noise note

**Accepted by the lead** after playing it: "Scratch is gone" (2026-11-16).

Measured against the native game this time: the tracer gained an `audio` command (mGBA's own output samples, 65536 a
second, to a file), and `tools/spikes/samus-mode/spinaudio.py` records Samus spinning in the station (Fusion's own
engine) and in the castle (Aria's driver playing her Fusion sound), the rooms' music faded out, with the hardware's
PSG registers and Aria's channels frame by frame.

- **Without the Screw Attack her Space Jump plays 0x6F, not 0x70.** Its second track is a noise note (voice 20, the
  PSG noise channel, key 0x52) with a deep LFO on it. Neither trial touched it: the first changed 0x70 only, and the
  reverb never reaches a PSG channel. VERIFIED (read: mf `SamusSpaceJumpingGfx` plays 0x6F every second spin, 0x70 is
  `SamusScrewAttackingGfx`'s; the header and voice read from the image).
- **The scratch: the noise sat on the highest noise the GBA makes.** In the castle NR43 stayed 0x00 for the whole
  note; in the station it moved 0x00, 0x80, 0x00, 0x15, ... (one value a frame, about 10 semitones each way).
  VERIFIED (measured, both). Why, read in both engines: Aria's driver clamps a noise key to its 60-entry table
  (`MidiKeyToCgbFreq`), so key 0x52 and anything above it is 0x00; Fusion's `GetNoteDelay` reads the table at
  key - 21 with no clamp, into the bytes after it (`sCgb3Vol`). And Fusion keeps LFOS as (value + 1) / 2 (mf
  `AudioCommand_LfoSpeed`), so the track's 127 steps the LFO by 64 a tick, onto the triangle's peaks, where Aria's
  steps by 127, next to its zeros; Fusion's depth is depth + 1 over 128 times 48/256 of a semitone (`unk_48c0`),
  Aria's 1/64 times 16/256. Aria's vibrato stayed between -1 and +5 semitones, all of it above the clamp.
- **The note did not end.** Her noise (release 6, from volume 4) went on about 24 frames after her landing, under
  everything, and her Screw Attack's buzz (release 0xD8) under her next jump. VERIFIED (measured). Two causes, the next
  two points; a third difference, Fusion's FINE ending a sound's notes at once (mf `AudioCommand_Fine`) where Aria's
  lets them fade, turned out not to show once those two were fixed: a switch that cut her notes at FINE changed
  nothing measured in her Space Jump or her Screw Attack (her shot ends the Screw Attack's sound by a stop in both
  games, her landing by her landing sound, a restart comes before FINE). Not changed.
- **Her landing did not end it.** In Fusion a sound replaces whatever its track group plays; here her group's sounds
  of one track and of two or more lie on two Aria players (`play`: the group's own, and the five-track player 1), so
  her landing (0x74, group 2, player 4) left her Space Jump's 0x6F (group 2, player 1) playing. VERIFIED (measured).
- **The noise was too loud against the rest of her sound.** Aria's mixer puts sample channels out at about a quarter
  of Fusion's level (her Screw Attack's sound, all samples, measured 3.9 times quieter: Aria feeds DMA A only,
  SOUNDCNT_H 0x030E against Fusion's 0x330E, and mixes lower) and PSG notes at the same level (the noise's start
  volume 4 in both), so in the castle her noise was about 12 dB louder against her own whoosh than in Fusion.
  VERIFIED (measured, the spectra by band and NR42).

**The fix** (`sound.c`): `sm_snd_mixer` takes the place of Aria's PSG step in its SoundMain (SoundInfo +0x28, put
there by `sm_snd_frame` whenever it holds Aria's `CgbSound`, which it then calls), so it runs once a sound frame
after the players' tick and before the PSG registers are written and the frame is mixed. For the channels playing a
track of one of her sounds (a player holding one of her header copies):

1. her noise note's NR43 is Fusion's: the table read at key - 21 unclamped (`sm_f_sNoiseTable`, read at run time),
   the key with Fusion's vibrato (its LFO phase kept in the sound block, stepped at each tick of the player's clock
   with the step in force before that tick's commands, as `UpdateTrack` does; a note's start puts the vibrato out,
   `unk_13 = 0`). Bend and tune keep Aria's terms (her Space Jump's noise uses neither; her other noise notes were not audited);
2. her PSG notes play at a quarter (the channel's volumes divided by 4 whenever Aria's driver works them out).

It looks at the four PSG channels only, and at her players only when one of them is busy: a first version that went
through all sixteen channels cost `samus-speed-mars-demo`'s beam measure 4.6 points (87.1 % of the frames at full
rate against 91.7 % without the hook, 88 wanted); this one measures 91.7 %. VERIFIED (measured, 2026-11-16).

And `play` asks her other player too: a sound of her group replaces (or yields to, on a checked group, by priority)
the group's sound on the other player.

Measured after (MARS demo image, `spinaudio.py`): her Space Jump in the castle has the station's shape, every band
from 0 to 16 kHz 11-14 dB below the station's (Aria's level for samples), frame by frame a steady quarter of it;
the noise's NR43 sequence is the station's, frame for frame; the noise ends 15 frames after its start, as in the
station, and in the frame she lands, as in the station. Her Screw Attack's sound follows the station's shape too (a
quarter, cycle by cycle) and ends at her landing; what remains for a few frames under the landing is Aria's own
reverb, which every castle sound has (no channel plays then). VERIFIED (measured).

Check `samus-spin-sound-mars-demo` (new): the same Space Jump in the station and in the castle (07-33, where she
spins without landing at first), every frame NR42, NR43 and her pose; judged, the castle against the station: the
NR43 sequence of the noise's first 15 frames, the frames until the noise ends, its start volume (the station's over
4), and the frames from her first landing with the noise sounding until it ends (within one). VERIFIED
(2026-11-16): station NR43 0x00 0x80 0x00 0x15 0x00 0x80 0x00 0x00 0x15 0x00 0x80 0x00 0x00 0x15 0x00 and the castle
the same, end 15 and 15, volume 4 and 1, landing 0 and 0. Mutations (`SAMUS_SPIN_MUTATE`): `pitch`
(`SM_MUT_NOISE_PITCH`), `psg` (`SM_MUT_PSG_FULL`), `group` (`SM_MUT_GROUP_SPLIT`): `pitch` holds the castle's NR43 on 0x00 for all 15
frames, `psg` starts the castle's noise at 4 (the station's over 4 is 1), `group` ends it 8 frames after her landing
(the station's 0); each fails its judgment and only that one (VERIFIED, 2026-11-16).

Not done: other sounds of hers with PSG notes were not listened to or measured one by one (the rules above apply to
all of them); the Screw Attack sound's buzz keeps Aria's sample mixing (no difference found there beyond the level);
when her shot ends a Screw Attack spin, the castle stops its sound 2 frames before the station does (measured, not
changed).

## 21. What remained: Graham, Legion's corpses, the frozen Flame Demon

**The lead** (`00-lead-directives.md`, 2026-11-16): "Frozen flame demon wings move with screen", "Graham still only
takes one hit before becoming undamageable", "Legion corpse spawns hurt Samus but can't be damaged". Measured with
`tools/spikes/samus-mode/bossfight.py` (a room, A through a scene, keys, every entity with HP or a hit handler) and
`freezeparts.py`, MARS demo image.

**Graham.** His fight in 09-04 starts after about 700 frames of A through his scene: a second Graham (enemy 0x6F,
1500 HP, defence 100, hit handler cvaos `sub_080D4C98`), whose +0x72 bit 2 lets the player's attack reach him only
in some states (VERIFIED, measured). Her first hit took 1 (1500 -> 1499) and then nothing more, though he stood in
reach: his +0x2D stayed 8 from that hit on (VERIFIED). +0x2D is Aria's damage flash (its draw code tests the low four
bits; read), which her pass (`weapons.c` `enemy_box`) took as "just hit, not yet again"; Aria's own collision step
never reads it (it lets each new attack hit once by the ids of the last three attacks, +0x74-+0x76, `sub_080421AC`,
read), and Graham's update never counts it down (VERIFIED, measured). Now a set +0x2D holds her off only for Aria's
own 8 frames after her last hit on that slot (a tick per frame in the weapons block, and her last hit's tick per
slot); an ordinary enemy counts its flash down within those 8 frames, so nothing changes for it.

What she does to him then is Aria's own rule against his defence of 100 (VERIFIED, measured 2026-11-16): her beam
(attack 30) 1 a hit, her missile (67) 10, her fully charged beam 24. 1500 HP at those figures is a long fight; the
damage scale is the lead's (section 1, "might tweak in future"). **Decided by the lead:** "Keep Aria's rule" (2026-11-16).

Check `samus-graham-mars-demo` (new): the scene, then 400 frames of her beam. VERIFIED (2026-11-16): his HP fell 8
times, 1500 -> 1492. Mutation `flash` (`SM_MUT_FLASH_HOLDS`, the rule of before): one fall (1500 -> 1499); fails.

**Legion's corpses.** Legion makes them with `EntityCreateInRange(0x49, 0xCF)` (read, the maker of `sub_0809F410`):
enemy 0x6C, 200 HP, their own hit handler (`sub_0809F6E0`). Her pass walked entity slots 0x1B-0x48 only, and the
corpses lay in 0x4B-0x56 (VERIFIED, measured); Soma's attack reaches them through each one's own update. Now the
pass also takes, from slots 0x49-0xCF, an entity with HP of its own, while its list (48 a frame) has room; the
per-slot memory of the flash rule and the power bomb's once-a-blast mask cover those slots too.

The cost, measured by `samus-speed-mars-demo` (VERIFIED, 2026-11-16): walking all 135 extra slots every frame took
her hit pass from 5.9 to 8.8 scanlines (6.5 wanted) and the beam measure to 82.9 % (88 wanted); her IWRAM code has
no room left (40 bytes), so the extra walk runs from the cartridge, where even 17 slots a frame cost 1.2 scanlines.
As built (`weapons.c` `high_live`): 6 of those slots are looked at each frame (all of them in 23 frames) into a
mask of slots holding an entity with HP, and each frame only the slots the mask names are taken, each asked again;
a corpse is reached at most 23 frames after Legion makes it. Measured with it: the pass 6.4, the beam measure 91.2 %
(91.7 % without the extra walk). The same check's "stray" judgment then counted one frame of IWRAM use that had not
happened (the range untouched, all seven of Aria's frames finding it disturbed): its choice byte is written once a
game frame and was read once an emulator frame, so at half speed the first read held the scenario before's choice.
The check now clears the byte before each disturbance (`samus_speed.py`); all four judgments as before.

Check `samus-corpses-mars-demo` (new): into 07-37 from 07-36, Legion's intro, 600 frames of her beam. VERIFIED
(2026-11-16): corpses in slots 0x4B, 0x4E, 0x50, 0x56, one of them 200 -> 170. Mutation `low` (`SM_MUT_LOW_SLOTS`,
the walk of before): no corpse loses HP; fails.

**The frozen Flame Demon.** Aria keeps an entity's position on the screen (+0x40/+0x44) and moves it with the camera
only when its +0x59 bit 1 is set (`sub_08000F60`, every frame: the position less the background's movement,
bgInfo[1] at 0x0200A0A0/0x0200A0A4; read, and the store found with the tracer's new `watch` command). His body has
the bit (+0x59 0x03); his eight wing parts do not (0x10, 0x00): their own update places them from the body every
frame (VERIFIED, measured). Frozen, their update is the unit's stub, so nothing placed them and they stayed where they
were on the screen: the camera 3 px left, the body still in the room, the wings 3 px with the camera (VERIFIED). Now
the stub (`freeze.c` `sm_frozen_update`) moves a frozen entity without that bit as Aria's step moves the others. The
audit's "moved while frozen" for Flame Demon (`m7-samus-freeze.md`) was this, not the audit's own artefact.

Check `samus-freeze-camera-mars-demo` (new): frozen, then 60 frames LEFT and 60 still. VERIFIED (2026-11-16): nine
parts frozen, the camera 216 -> 213, no part moved in the room. Mutation `screen` (`SM_MUT_FROZEN_ON_SCREEN`):
the eight wing parts 3 px left in the room with the camera; fails.

Not done: Giant Ghost and Demon Lord, the audit's other "moved" flags, were not re-run against this; any other
frozen part without the bit is covered by the same rule (INFERRED).

## 22. Small tweaks: damage, the jingle, gears, the Grand Cross

**The lead** (`00-lead-directives.md`, 2026-11-16): six notes. Spikes: `bossfight.py` (now with timed writes,
reads, a hero switch and the tracer's store watch), `platscan.py` (a sector's rooms: standable objects, moving
objects, shapes), `roomwalk.py`. MARS demo image.

**Her damage** ("Can we scale it so a fully upgraded beam does 20 damage to Chaos core with all eyes down? And a
fully upgraded missile does 50"). Chaos's core (enemy 0x70, slot 0x1B, 9999 HP) has defence 120 and stays out of
reach (+0x72 bit 2) while eyes are up; its second form's defence is 20 an eye still up plus that 120 (cvaos
`sub_080A4C0C`, read; 120 measured), so 120 with all eyes down. MARS's fully upgraded beam is worth 5 (2 + wave +
ice + wide) and its missile 45 (measured; the demo's kit is fully upgraded: setting every upgrade bit changes
nothing). Aria's own step gives 20 for an attack of 98 and 50 for 155 against 120, so beams are now x 98/5 and
missiles x 31/9 (`weapons.c` `shot_attack`; section 1's x 6 and x 3/2 before). Against an ordinary enemy her beam is
now 97 (a zombie, defence 1), her charged beam's attack 196 (72 against the core). Bombs, power bombs and contact
keep x 3. Check `samus-damage-mars-demo`, its raised defence now 120: VERIFIED (2026-11-16), her beam's attack 98
taking exactly 20 and her missile's 155 taking exactly 50, Aria's own number drawn each time.

**The item jingle** ("item pickup jingles are interuptted if another sound occurs during it"). The jingle (Fusion
0x10, group 0, seven tracks) plays on Aria's five-track player 1, where her sounds of two tracks or more go too; most
of her weapon sounds have two (group 3: 22 of them; her missile's 0xD0 in group 4). In Fusion the jingle is on its
own music track group and nothing of hers touches it. Now (`sound.c` `play`): while one of her music groups' sounds
(0, 1) holds player 1, a sound of another group goes to its group's own player with its first track; and her music
groups' sounds take priority 0xFF there, above every effect of Aria's (StartSong replaces a song only for one of at
least its priority). Her own priorities are compared on their Fusion headers. Check `samus-pickups-mars-demo`,
extended: the Missiles just taken are fired every 8 frames for the jingle's first 120 frames. VERIFIED: a sound of
two tracks asked for, and the jingle runs its own 416 frames to Aria's music (416 undisturbed). Mutation `jingle`
(`SM_MUT_JINGLE_OPEN`): the jingle gives way after 118 frames; fails.

**The Reservoir's sideways platforms** ("don't move Samus when she stands on them"). Not reproduced. In sector 7
(07-00 to 07-55; `platscan.py`) the one object that moves sideways is 07-19's raft (special object 0x2A, cvaos
`Object2AUpdate`): it goes right at 1 px a frame to about x 435 and back left. Ridden from the start, she is carried
both ways with it (x 103 -> 451 out, 447 -> 390 back, the raft's own figures), named as the object she stands on
the whole time; what took her off, twice, was a hit (a fish, a Medusa Head). Its other standable objects (object 0x29
in 07-19 and 07-29) move up and down and carry her too. VERIFIED (measured). The lead's room or case is asked for.
(The Clock Tower's 06-06 and 06-23 have the same raft object.)

**The Clock Tower's gears** ("can be dropped down through - shouldn't be able to"). The gears are shapes (the
object at 0x0201316C: 06-04, 06-05, 06-10, 06-12, 06-13, 06-14, 06-21, 06-22; measured). Her bridge answers a gear's
surface as Fusion's one-way platform, and Fusion drops through one on A with DOWN held (mf
`SamusSetForcedMovementForJumpingOrDropping`, `FORCED_MOVEMENT_MID_AIR_DROP`, read): measured on 06-04's gear, she went
from y 223 to 388, where A alone is a jump back onto it and Soma never goes below the gear (its turning rim carries
him down to 258). Now (`samus.c`): on a frame A is pressed with DOWN held and a gear's surface is under her feet,
Fusion is not told of DOWN, and she jumps. Check `samus-gear-drop-mars-demo` (new): Soma and her on 06-04's gear,
DOWN held with A tapped, 60 frames. VERIFIED: neither below the gear's centre (Soma 258, she 223). Mutation `drop`
(`SM_MUT_GEAR_DROP`): she falls to 424; fails.

**Julius's Grand Cross** ("doesn't pull Samus"). Julius (enemy 0x6E, 05-06, 6000 HP, defence 80) floats up in state
8 for his Grand Cross when hurt (measured with his HP written down to 1500). It pulls Aria's hero through the room's
shape: the cross registers itself at 0x0201316C, and Aria's player code asks the shape for a sideways push every
frame and adds it to the hero's x (cvaos `sub_08014A04`: entry 5 of the shape's table at +0x10, called with the shape
and the hero's room x and y + 1; found with the tracer's store watch, which saw the hero's x moved by his own code and
no store from Julius). The cross's push (`sub_080D23B8`) is 1 px a frame towards it, more while the hero runs.
Measured: Soma pulled from x 65 to Julius's 156 in 120 frames; she stood at 132. Now her update asks the shape's push
too (`samus.c`), in the air or not as Aria's does, through the carry's accumulator -- except a gear's push
(`sub_0805A840`, its turning), which carried her as it carries Soma for 80 frames (x 87 -> 50, his 89 -> 51) and then
off its rim where he stays on: left out, as before, and not asked for. Check `samus-grand-cross-mars-demo` (new): Soma
and her in 05-06, Julius's HP written down, no key. VERIFIED: both pulled onto Julius's x (0 px) during state 8.
Mutation `none` (`SM_MUT_NO_SHAPE_PUSH`): she stays 97 px off; fails.

**The crash after Chaos** ("no big deal as this is a reset anyway"). Not looked into: reaching the ending needs his
core beaten through its eyes, and the lead ranks it low.


## 23. Notes from a full playthrough, and the beam's scale again

**The lead** (`00-lead-directives.md`, 2026-11-16): seven notes after a full playthrough of the playtest mode, then
one more on her beam. Spikes: `roomwalk.py`, `warp.py`, `freezeparts.py` (its owner walk). MARS demo image.

**The title music** ("Music doesn't loop on title screen"). Aria's title song (27, on Aria's player 0) ends: its
seven tracks reach FINE with no GOTO back (read from the image); Aria's own title moves on before it ends. Fusion's
title song loops by its own GOTO. Now (`src/kernel/front.c` `sound_frame`): when Aria's player 0 has run (its clock
above 0) and no track is left alive, the song starts again. Check `frontend-music` step L (new): every track ended as
FINE ends it, 60 frames in; within 12 frames song 27 plays again from its start. VERIFIED. Mutation `no-loop`
(`AOF_KFRONT_TEST_NO_LOOP`): the player stays silent (no track alive, clock stopped at 45); fails.

**The pseudo Screw Attack** ("spin jumping into an enemy with a full charge should do damage to that enemy. If the
damage is enough to kill, Samus isn't damaged. If it's not enough, it's a trade"). Fusion's rule (mf
`SpriteUtilCheckSamusPseudoScrew`, `ProjectilePseudoScrewHitSprite`, read): in a spin jump (poses 0x0A, 0x0B), a wall
jump (0x15, 0x16) or a Space Jump (0x1D) with the charge full (`chargeBeamCounter` at least 64), what she touches takes
the pseudo screw's damage and the charge is spent. MARS's figure is 15 + 11 x (2 x (plasma + wave) + ice + wide) / 2
(48 with every beam; `beam-stacking.s`, read). Her hit pass had no such case. Now (`weapons.c` `sw_hit_pass`): in
those poses with the charge full, an enemy she touches takes it as a beam hit (type 19), the charge goes to 0, and
the contact does not hurt her; an enemy left alive then hurts her, as her charge is gone. Check
`samus-pseudo-screw-mars-demo` (new): 03-05's lone Minotaur (200 HP, defence 12); 02-07's has other enemies about,
and one of them took the spin. VERIFIED: as he is, he dies (200 -> -690) and her energy stays 99; with his HP raised
to 12288 he loses 890 and she 5 (99 -> 94). Mutation `none` (`SM_MUT_NO_PSEUDO_SCREW`): he lives both times and she
is hurt; fails.

**The doorway of the boat room** ("When walking into the tall room in Eastern Reservoir with the boat pushing puzzle,
there's a weird clipdata in the doorway that partially blocks Samus"). "Eastern Reservoir" is the randomizer's name
for the Reservoir's east side (diamondsoul's notes on fuse's logic; its "Eastern Boat" items are in 07-17 and 07-25).
The tall room is 07-25 (2 x 4 screens), its boat special object 0x14 at (80, 440). The boat registers itself as the
room's shape (0x0201316C), as the Clock Tower's gears do. Her bridge answered every registered shape with the gear's
own floor, a circle about the shape whose radius is its +0x18; five objects register a shape (cvaos `sub_08022088`'s
five callers, read: the gear, Julius's cross, the waterfall zone 0x0C, the Arena's elevator 0x17, the boat), and the
boat keeps its room x there, 80: a circle of 80 px about it, which rose across the room's left doorway like a ramp.
Now (`samus.c` `shape_surface`) the circle is the gear's only, known by its table's push (entry 5, `sub_0805A840`).
Check `samus-boat-mars-demo` part A (new): out through the left doorway into 07-23, then back in with RIGHT. VERIFIED:
she walks in along the doorway's floor (y 415) and on. Mutation `circle` (`SM_MUT_ANY_SHAPE_CIRCLE`): she is lifted
to y 400 in the doorway and held at x 8-10, the lead's report; fails.

**The boat** ("That same boat in the above room can't be pushed"). The boat (variant 1, cvaos `sub_08052340`, read)
waits in its state 1 and moves itself a quarter pixel a frame to the right on every frame its +0x14 bit 0 is set,
clearing +0x14 at the end of its update. The bit is set by its shape table's entry 3 (`sub_08052180`), Aria's hero's
right-side test, which is also the wall that holds him against it. Measured on Soma: pushed from x 80 to 98 in 80
frames, it slides off down its slope (state 2), lets the shape go and falls into the water. Her bridge never asked
the shape's sides: she walked through it. Now (`samus.c` `boat_snapshot`, `boat_at`), while the room's shape is the
boat, it is a 48 x 20 px box in her bridge's answers (its middle +-24, its y -12 to +8: the hull), and while she
holds RIGHT on the ground against its left side the bit is set for it before it runs; it is also in Aria's standable
list, which already carried her across its top. Check `samus-boat-mars-demo` part B: RIGHT from the low ground left
of it. VERIFIED: it moves (80 -> 92) and slides off. Mutation `air` (`SM_MUT_BOAT_AIR`): it stays at 80; fails.

**The Minotaur's axe** ("Red minotaur (and I assume regular ones too) axes aren't frozen when frozen with ice"). A
Minotaur's axe is three entities hung from him by +0x14, a chain (the first's +0x14 him, the next's the first:
measured on both, 02-07's enemy 0x15 and 08-07's 0x58). Her freeze took the enemy and its children by +0x1C only.
Now (`freeze.c` `freeze_group`) it follows +0x14 too, both ways, to entities only (slot 0x1B or above, not a boss).
Check `samus-freeze-axe-mars-demo` (new). VERIFIED: both Minotaurs frozen with all three of their axe's entities.
Mutation `owner` (`SM_MUT_FREEZE_NO_OWNER`): none of them; fails.

**Her shinespark through warps and saves** ("Can we pause the shinespark timer when warping and saving?"). Fusion
counts a stored shinespark down in `SamusUpdate` (mf: `gSamusAnimationInfo.shinesparkTimer`, 180 frames from the
crouch, one a frame). Her update runs on while Aria holds the player (the statue's save, the warp's start; Aria's
other states, the warp map and a room change, run none of her update and the store waits there by itself), so a
warp used 166 of it and a save 142. Aria's hold is `SetPlayerInput`'s priority (bits 2-7 of 0x0200001B), set by the
holding object after her update and cleared by `UpdateInput` at the top of the next frame (cvaos `main.c`, read;
the tracer's store watch: every frame cleared by 0x080008F4 and set by the statue's 0x08054DBF); her update never sees
it. Her draw hook runs before `UpdateInput` in Aria's main loop, so it copies the hold for her next update
(`samus.c` `SPARK_HELD`, the weapons block's +0x2F6), and while it is set the frame's step of the timer is taken back
(but from a value 4 modulo 16, let go one more so that Fusion's sound is not asked every frame). Check
`samus-spark-hold-mars-demo` (new): the store written to 180 at 00-01's warp point and at 00-14's statue. VERIFIED:
no fall under the hold; 176 left when the warp lets her go, 178 when the save does (the frames before the hold
starts are counted as Fusion counts them). Mutation `runs` (`SM_MUT_SPARK_RUNS`): 0 and 25 left; fails.

**Julius and her crouch** ("Julius doesn't recognize when Samus is morphed or crouched. When Soma crouches, Julius does
a crouching whip attack to counter"). Julius's whip (cvaos `sub_080D0334`, his state 7, read) takes his crouching
whip (animation 6) when the hero's flags (slot 0 +0x10) have bit 10 set, his standing one (5) when not; Soma's code
sets it as he crouches. Now (`samus.c` `idle_state`) it is set while she crouches (Fusion's poses 7-9) or is in the
ball (0x0C-0x10, 0x12), and cleared otherwise. Check `samus-julius-crouch-mars-demo` (new): his whip forced against
Soma crouched, her crouched, her in the ball and her standing. VERIFIED: 6, 6, 6 and 5. Mutation `flag`
(`SM_MUT_NO_CROUCH_FLAG`): 5 for her crouched and in the ball; fails.

**Her beam, early and late** ("Is it possible to change the scaling so the starting beam does 10dmg to a Merman, but
the full beam remains what it currently is? Make the base beam weaker but give the upgrades more weight"). The Merman
is enemy 3 (20 HP, defence 3: Aria's enemy table at 0x080E9644, read). MARS's plain shot is worth R = 2 + wave + ice +
wide: 2 at the start, 5 with every beam. Its attack is now (86 R - 136) / 3 (`weapons.c` `beam_attack`): 12 at the
start, which Aria's step makes 10 against defence 3, and 98 with every beam, as before (20 against Chaos's core); 40
and 69 between. Her charged shots, flares and pseudo Screw Attack take the same factor of their own figures, (86 R -
136) / 3 R: 6 at the start, 98/5 with every beam. Missiles, bombs and contact are unchanged. A vanilla Fusion base
keeps 98/5 (its beams do not stack). Check `samus-damage-mars-demo`, extended: her beams taken away and the enemies
given defence 3. VERIFIED: attack 12, 10 taken and drawn; the full beam still 20 against 120. Mutation `flat`
(`SM_MUT_BEAM_FLAT`): attack 39, 37 taken; fails.

Not done: the Reservoir's sideways platforms (section 22) still wait for the lead's case; the crash after Chaos is
not looked into.

## 24. The pseudo Screw Attack, one charged shot strong

**The lead** (`00-lead-directives.md`, 2026-11-18): "Psuedo screw attack is wayyy too strong. It should be equal in
strength to the damage of one charged beam shot (whatever beam Samus currently has)".

Section 23 gave the spin MARS's pseudo screw figure (15 + 11 x (2 x (plasma + wave) + ice + wide) / 2, 48 with every
beam), through her beams' scale. Her charged shot's own figure is MARS's `ChargedBeam_CalculateDamage` (cached each
frame by `sw_mars_damages` in the weapons block's +0x3A; 10 with the demo's kit, every beam: measured), so the spin was
nearly five charged shots. Now (`src/samus/weapons.c` `pseudo_damage`) the spin's figure is `damage_of` of the charged
type Fusion's own charged shot takes (mf `ProjectileUpdate`'s charged-beam case, read: wave, else plasma, else wide,
else charge, else normal), which on a MARS base is +0x3A; it still goes to Aria as a beam hit (`shot_attack`'s beam
scale, `beam_attack`), as a charged shot does, so the attack and Aria's defence step are the same as the shot's.
INFERRED: on a vanilla Fusion base the figure is that charged type's entry of Fusion's table (not measured: the check
runs on the MARS demo).

Check `samus-pseudo-screw-mars-demo`, extended: a third session C fires one charged shot into 03-05's Minotaur (his HP
raised) as the yardstick; K sets his HP to what C took; T compares. VERIFIED (2026-11-18): the charged shot took 181
(attack 196, type 8); in K the spin killed him from 181 and her energy stayed 99; in T the spin took 181 (attack 196,
type 19) and she lost 5 (99 -> 94). Mutations: `figure` (`SM_MUT_PSEUDO_FIGURE`, the old figure): T took 890 against
181; fails. `none` (`SM_MUT_NO_PSEUDO_SCREW`): K and T fail.

## 25. The waterfall: the Gravity Suit and a Speed Booster run or a shinespark

**The lead** (`00-lead-directives.md`, 2026-11-18): "change the waterfall so the requirement is two-pronged: Must have
gravity suit, and must be speed-boosting or shinesparking to get through".

07-33 (read from the ROM, `tools/spikes/samus-water/room_cells.py`; VERIFIED): 512 px wide; the pool x 64-383, its
surface at y 1184 and its floor at 1216; the falling water x 352-383 above it, down to y 1175; the ground of the
surface level (feet at 1183) left of x 64 and right of x 384, with the room's exits on that level. Section 3's push
zone (x 344-392, y 1088-1232) covers the pool's right end and the right side's lip, so the way on, at the surface
level, crosses it.

Now (`src/samus/samus.c` `waterfall_check`) she passes only with the Gravity Suit **and** while Fusion has her
speed-boosting (`gSamusData.speedboostingCounter`, +6, non-zero: Fusion's own test of a damaging Speed Booster run,
mf `SpriteUtilCheckSamusDamagingPose`, read; Fusion holds it at 1 through a shinespark too) or in a shinespark's poses
(0x23-0x25, the delay before, the spark, the delay after). Otherwise Fusion's knock-back throws her as before. A run
that ends inside the zone (she stops, or meets a wall) is thrown at once.

Check `samus-waterfall-mars-demo`, extended (sessions N, S as before; G changed; B and K new). Fusion's boost needs
140 frames of running before its cap rises, and no floor of 07-33 is that long, so B puts her run in place once Fusion
has her running (its run counter, +0x0F, 160; her x velocity at the boost's cap, 0xA0), and Fusion's running keeps it.
VERIFIED (2026-11-18): G (Gravity, walking) thrown twice, never past x 345; B (Gravity, the boost, LEFT from x 460)
no throw, from 460 to 228, the counter running 36 frames; K (Gravity, a stored spark, RIGHT from x 40) no throw,
the spark (poses 0x23, 0x24) to x 472. Mutations: `gravity` (`SM_MUT_WATERFALL_GRAVITY_ONLY`, the suit alone as
before): G is not thrown; fails. `none`: S and G walk to x 376 (the pool's right wall) unthrown; fails.

## 26. Her Speed Booster run on the water (Undine's effect)

**The lead** (`00-lead-directives.md`, 2026-11-18): "make it so Samus has the undine effect while she's running in a
speed boost, so she can run along the surface of the water, but only while in a speed boost".

Undine (Aria's yellow soul 1) lets Soma walk on the water's surface. Measured (VERIFIED, check below): Soma with Undine
walks from 07-33's left ground over the whole pool with his feet at y 1183, the ground's height and the row above
the water. Without it Samus could not run there at all: in the water Fusion slows her without the Gravity Suit, and
its slowed physics clear the Speed Booster's counter (`m5-samus-water.md` 5), so her run died at the pool's edge
(measured: the counter stopped at x 67, her feet at 1186).

Now (`src/samus/samus.c` `undine_cell`, `float_depth`): while Fusion has her speed-boosting
(`gSamusData.speedboostingCounter` non-zero, as in section 25), the water's top 8 px are a one-way floor for her
bridge, as an Aria thin floor's cell is, asked before a cell's own shape (07-33's pool edge is a water cell that is a
slope: 0x49, read from the ROM). She lands and runs on the surface with her feet out of the water, so Fusion does not
slow her and the run goes on; when the run ends (Fusion clears the counter as soon as her speed drops) the band is
gone and she goes into the water as before: the float's line without the suit, the floor with it. Only the top of
the water is the band, so with the suit on a pool's floor her run stays on the floor. The bridge's skip of empty cells
does not skip a water cell while the band exists; a first build that switched the skip off altogether cost frames
(her spark through 07-33 reached x 406 in 110 frames instead of 472, measured) and was replaced. The band's test is
inlined and asked only where a cell would otherwise be air or a slope, water bit first: as a call on every query it
cost 1.4 scanlines of her update (`samus-speed-mars-demo`: 85.0 running and firing in 00-00, 83.6 before this work,
at most 84 wanted); now 84.0, and its beam case 84.6 % of Aria's frames, as before (VERIFIED, 2026-11-18).
RAM: EWRAM 0x0203D3F0-0x0203D3F3 (`m3-heroes.md` 6).

Check `samus-undine-mars-demo` (new; `tools/emu_checks/samus_waterfall.py`): Soma with Undine as the yardstick, then
her run from the same ground with the suit (let go after 30 frames) and without it. VERIFIED (2026-11-18): Soma's feet
at 1183 over the pool; with the suit her feet at 1183 on 25 boosting frames over the pool (the band counted 26), and
after she let go she went down to the floor, 1215; without the suit at 1183 on 56 frames, never slowed there, and the
falling water threw her back at x 347 (section 25's second prong). Mutation `none` (`SM_MUT_NO_UNDINE`): with the suit
she runs down the pool's edge into the water (1191, 1196, ... 1215), without it the counter stops at the edge and she
floats at 1205, and the falling water is never reached; fails. `samus-waterfall-mars-demo` passes on this build
(K's spark again to x 472).

## 27. Chaos's statues lock her abilities

**Superseded in part (2026-11-26, batch 14, `m14-goal-castle.md` 5.5):** each lock now lasts while its statue lives
(HP above 0), not only while it casts, and the yellow spell no longer drains her missiles. The section below is the
round 7 build as it was.

**The lead** (`00-lead-directives.md`, 2026-11-18): "The statues in Chaos Phase 1 need a function for Samus. For Soma
they lock up his souls. For Samus let's lock her abilities. Red statue: Samus can't charge her beam / Blue statue:
Samus can't use Screw Attack or Space Jump / Yellow Statue: Samus can't use missiles".

**What Aria does** (read: cvaos `EnemyChaosUpdate`, `sub_080A2B90`; measured, `tools/spikes/samus-mode/bossfight.py`
in 11-20). Chaos's first phase (slot 0x1B) has three statues (slots 0x4C, 0x4F, 0x52; update `sub_080A2B90`, +0x10
Chaos, +0x22 the index), each with an orb (a child entity, `sub_080A4184`, with its own OBJ palette row: index 0 red,
1 blue, 2 yellow, read from palette RAM and seen on the screen). Chaos's +0x15 lets them in one by one, and each casts
its spell from a state of its own (+0x0B: index 0 state 10, `sub_080A32B0`'s three shots, 100 frames; index 1 state
30, `sub_080A39DC`; index 2 state 20, `sub_080A35A0`, about 250 frames each) back to 0. During `sub_080A35A0` Aria
takes Soma's MP a point a frame (`sub_08022060(1)` at 0x080A3866, read; the store watch: 0x0201327C falling by one a
frame), so his souls, which cost MP, are dead while it lasts. A store watch on his block (0x02013100-0x020133FF) and
Aria's globals (0x02000000-0x020004E0) through the fight found nothing else of his written: no seal flag, no status
(his ailment word 0x02013270 untouched). VERIFIED (measured, 2026-11-18). So the lock is the spell's: while a statue
casts. INFERRED: that the lead's "lock up his souls" is this.

**For her** (`src/samus/samus.c` `statue_lock`, run inside her swap each frame; `kinds_scan` marks Chaos's room by his
update in slot 0x1B, so other rooms walk nothing): while a statue of a colour casts, its abilities are off in Fusion's
own equipment words, as her pause page's toggles switch them (`m4-samus-life.md` 5): red the Charge Beam
(`gEquipment.beamStatus` bit 0) and any charge she holds; blue the Space Jump and the Screw Attack (`suitMiscStatus`
bits 2 and 3); yellow every missile (`weaponsStatus` bits 0-3, mf `MBF_ANY_MISSILE`: Fusion arms no missile without
them, mf `samus.c`, read). What the lock took is recorded and given back as soon as that colour stops casting or she
leaves; a bit she switched off herself is not switched on. RAM: EWRAM 0x0203D3F4-0x0203D3F9 (`m3-heroes.md` 6).
Symbols: `sm_aria_chaos_update` (0x080A4340), `sm_aria_chaos_statue_update` (0x080A2B90), compared, never called.

Check `samus-chaos-statues-mars-demo` (new; `tools/emu_checks/samus_late.py`). VERIFIED (2026-11-18): her kit
before the fight 0x1F, 0x3F, 0x7F; the red statue cast on 101 frames, the blue on 236, the yellow on 312 within 620;
on no frame did a bit differ from the rule (taken while its colour cast, as before otherwise); her charge, B held, 0
under the red statue and up to 79 elsewhere; her words as before once none cast. Mutation `none`
(`SM_MUT_NO_STATUE_LOCK`): her words never change and her charge reaches 79 under the red statue; fails.
Not done: no message or sound tells her a lock is on (Soma has none either: his MP bar empties).

## 28. Her arrival in Chaos's second phase

**The lead** (`00-lead-directives.md`, 2026-11-18): "Samus spawns in to the Chaos Phase 2 too low into the floor".

Measured (`tools/spikes/samus-mode/bossfight.py`; VERIFIED, 2026-11-18): Chaos's first phase ends in his own death
sequence (EnemyChaosUpdate's state 3, reached in the check by setting it), which takes the hero into 11-22 and puts
slot 0 at (80, 208). 11-22's floor top is y 192 (its cells, read from the ROM), so that is 16 px inside it. Soma's
own collision lifts him out within a frame: 208, 199, then 191. Her unit takes slot 0's place whenever the engine
moves it (a door, a room load), with her feet on slot 0's row, and Fusion's collision never lifts her out of solid
ground: she stood at 207, inside the floor, where she stayed.

Now (`src/samus/samus.c`, that resync): when the engine has put her feet inside solid ground (Fusion's solid flag at
her centre, `clip_at`) in Chaos's second phase (a slot 0x1B-0x48 holding `EnemyChaos2Update`, 0x080A6ED4: slot 0x1C
in 11-22, measured), they go up to the first row above it within 32 px, the floor's top, where Soma's are. Only
there: the first build lifted her at every arrival inside ground, and `make test` showed that the checks' own room
requests (`aria_room_request`) also put slot 0 16 px into a floor (00-03: y 207 under a floor top of 192), with
`samus-damage`, `samus-pickups` and `samus-speed` measured on her standing there; lifted, `samus-damage`'s P session
found its zombies under her shots (0 hits) and `samus-pickups` lost its Screw Attack step. ASSUMED: that in play
(doors, warps) Aria does not put slot 0 inside ground elsewhere; a general lift would mean re-measuring those checks.
RAM: EWRAM 0x0203D3FA (`m3-heroes.md` 6), the lifts counted. Symbol `sm_aria_chaos2_update`, compared, never called.

Check `samus-chaos-arrival-mars-demo` (new; `tools/emu_checks/samus_late.py`). VERIFIED (2026-11-18): Soma 208, then
191; she 208 for the frame before her update, then 191, both at x 80. Mutation `floor` (`SM_MUT_ARRIVE_IN_FLOOR`):
she stays at 207; fails.

## 29. A Dryad's seeds no longer stunlock her

**The lead** (`00-lead-directives.md`, 2026-11-18): "Dryad was able to hit me with seeds and stun me and then hit me
with more seeds while I was stunned, effectively stunlocking me. Should probably be invulnerable to seeds while
actively being hit by them".

**What a seed is** (read: cvaos `sub_080AE7E4`; the Dryad is enemy 0x46, `EnemyDryadUpdate`, three of them in 07-20,
found in the ROM's room entity lists). A seed the Dryad throws that reaches the hero goes to its state 3: for 120
frames it rides on him (his x, his head's y), and every 16 frames it asks Aria's `sub_08021654` for a hit of kind 2
with its own attack; then it lets go. `sub_08021654` does nothing while the player's invulnerability counter (slot 0
+0x1E) is set (its first test). Measured in 07-20 at x 250, no key (VERIFIED, 2026-11-18): on Soma, six ticks 16
frames apart took him from 320 to 0, and he was never thrown (his state 0, then his death); on her, before this
change, seven hits in 110 frames (99 -> 43), each answered by her unit with Fusion's hurt pose (pose 0x11, the
knock-back, the invincibility timer back at 48), so she was thrown again before she could act.

**Now** (`src/samus/samus.c` `seed_guard`; `kinds_scan` marks a room holding a Dryad): while a seed rides on her and
Fusion's invincibility from her last hit still runs (`gSamusData.invincibilityTimer`, held at 48 through the hurt pose
and counting down after it), slot 0's +0x1E is held, so the seed's ticks do not land; once the hold is over a seed
still riding may hit her again. While it holds, nothing else of Aria's hits her either (Fusion's own invincibility
after a hit, which her unit otherwise leaves to Aria). RAM: EWRAM 0x0203D3FC (`m3-heroes.md` 6). Symbols:
`sm_aria_dryad_update` (0x080AEB8C), `sm_aria_dryad_seed_update` (0x080AE7E4), compared, never called.

Check `samus-dryad-seed-mars-demo` (new; `tools/emu_checks/samus_late.py`). VERIFIED (2026-11-18): Soma, six ticks
(frames 215 to 295); she, two hits (frames 215 and 295, 99 -> 83), none while the last hit's hold ran, and between
them she stood free (poses 4, 6, 0). Mutation `stunlock` (`SM_MUT_SEED_STUNLOCK`): seven hits (99 -> 43), six of them
inside the hold; fails.
INFERRED: the lead's "while actively being hit" is read as the hit's own hold (the throw and Fusion's invincibility
after it); a shorter reading (the throw only) would let the third tick in after about 25 frames.

## 30. What `make test` found after sections 24-29

The suite (187 unit tests, 219 emulator checks with the four new ones) failed three checks after these sections,
each traced (VERIFIED, 2026-11-18, by builds of the tree before section 24 exported to a scratch folder, and by
switching each new piece off with its mutation define):

- `samus-damage-mars-demo` and `samus-pickups-mars-demo` (its Screw Attack step): section 28's lift at every arrival
  (above). Narrowed to Chaos's second phase.
- `samus-speed-mars-demo`: section 26's band test as a call on every collision query (above). Inlined and moved.
- `samus-pickups-mars-demo`, its jingle step: after the Missiles are taken, her missiles are fired during the jingle
  to show that a sound of two tracks does not end it; the only such sound among them is the missile's burst (0xD0),
  which came only when a missile met something near her. Any change of a frame in the scenario's timing (sections
  26 and 27 each gave one: the pool's items one pixel lower in their bob at the same step) left only fire and thrust
  (0xCE, 0xCF) and failed it, on a tree whose new code never ran there (the band off, no statue, no Dryad). The
  check now fires them aimed diagonally down (L held, then DOWN: mf `SamusAimCannonStanding`), so each bursts on the
  floor: VERIFIED, 0xD0 with every shot, the jingle 416 frames; its mutation `jingle` still fails (the jingle given
  way after 38 frames).

## 31. Her sideways shinespark rides the castle's slopes (the bonk at 07-20's first ledge)

**Undone the same day at the lead's word (section 32).** Kept as the record of what was measured.

**The lead** (`00-lead-directives.md`, 2026-11-18): "Samus bonks on the ledge at the start of the hallway leading to
the waterfall, she should be able to store a shinespark here", and, asked where: "The ledge is in 07-20, coming back
from the waterfall. It blocked a shinespark started horizontally in the warp room heading to the right through the
doorway."

**What it was** (VERIFIED, 2026-11-18, MARS demo image, scratch spikes driving `sram_trace`, collision read as the
unit's `aria_cell_fast` reads it). The warp room is 07-40 (one screen, its only door into 07-19's top; its exit
doorway's sill is 32 px above its floor, so a spark from its floor or its warp platform ends on the wall under the
doorway). A spark fired right from the sill, RIGHT let go once it starts, crosses 07-19's top on one line and enters
07-20 at its left end, where the floor (y 160 in Aria's room) carries a mound 16 px high: 1:4 slopes over x 32-95, a
top at x 96-127, steeper slopes down to x 159. Fusion flies a sideways spark at one height and counts it as mid-air,
so every frame it asks `SamusCheckLandingCollision` (mf `samus.c`, read); where a slope rises under her feet that is a
landing, and `SamusSetLandingPose` ends the spark: a Speed Booster run when the spark's direction is held (VERIFIED:
pose 3, speed 160), else the bonk, `SPOSE_DELAY_AFTER_SHINESPARKING` (VERIFIED: pose 0x25 at x 62, on the mound's
first slope). Fusion's own rooms keep slopes off its spark lanes; the castle's floors are full of them. Fusion also
starts a spark from the ground with a hop and flies it 8 px above the floor (VERIFIED: y 151 on 07-20's floor, where
Soma stands at 159).

**Now** (`src/samus/samus.c` `spark_ride`, before Fusion's collision, beside `stair_snap`): Fusion's line stays. Only
where Aria's floor rises into the clearance the spark started with does the line rise with it (the surface under her
centre and under both feet, the highest, within `SNAP_UP` above or `SNAP_DOWN` below, as her feet follow it when she
runs: m5's stairs rule, `stair_snap`), and past it the line comes down with the floor again, but only as far as it rose,
never below Fusion's line: over a pit or a slope going down she flies on straight, as Fusion's spark does. A rise of
more than `SNAP_UP` (8 px) in a frame is a wall and still ends the spark. Only the sideways spark (`forcedMovement` 1);
the upward and diagonal ones are Fusion's as before. RAM: the late block's +0x0E (the clearance, measured in the delay's
pose before the spark: 0 with no floor within 16 px) and +0x0F (px the line stands above Fusion's) (`m3-heroes.md` 6).

Measured after the change (VERIFIED, 2026-11-18): the lead's route, from 07-40's sill, RIGHT let go: y 151 through
07-40 and 07-19 (Fusion's line, unchanged: 07-19's slopes going down and its shaft are passed straight), up the mound
to 135 (16 px risen, 8 px above its top, where Soma stands at 143), back to 151, and still a spark at x 436 of 07-20.
From 07-40's floor, its warp platform's 1:1 stairs: up 16 px in four frames, along the platform, down again, then the
bonk on the wall under the doorway (x 200), as before. In both runs the spark waits 190 frames at its first door: the
area's name ("Underground Reservoir") is shown there, INFERRED because Aria's room request that put her in the room
skipped the area's entry; not seen on a walk from outside.

**The lead's choice.** This replaces the spark's half of the stairs decision of 2026-11-12 ("match shinespark
behavior to the station", which the first `make test` after this change caught: `samus-stairs-mars-demo` held her
spark to ending into a run at 00-00's stairs). Asked, the lead chose "Spark rides slopes" (`00-lead-directives.md`,
2026-11-18, "the bonk ledge's place"). `samus-stairs-mars-demo` now judges the ride: her spark stays a spark up
00-00's stairs and past their top, its height above Soma's feet 7.25 on the flat, 8.25 to 9.25 on the stairs (her
leading foot on the higher step) and 7.25 past the top (VERIFIED, 2026-11-18); its station session (T, Fusion's own
rule on her native engine) is kept. New mutation `lands` (`SM_MUT_SPARK_LANDS`): the spark ends into a run at x 315
on the stairs; fails.

Check `samus-spark-ride-mars-demo` (new; `tools/emu_checks/samus_late.py`): Soma walks 07-20's mound from x 8 (the
yardstick for the floor: 159, the top 143); her spark from the same place, RIGHT let go once it starts. VERIFIED: on
the floor 151, at the top 135, risen 16; past the mound 151 again, risen 0; a spark to x 374 in 90 frames, no bonk.
Mutation `lands` (`SM_MUT_SPARK_LANDS`): the bonk at x 62; fails.
ASSUMED: a Speed Booster run in 07-20 (the lead's "store a shinespark here") needed no change: the item's first
measurements (walks and runs put in place from x 8, with and without the Gravity Suit, enemies held off) went over
the mound without a stop.

## 32. Section 31 undone: her spark ends at a slope as Fusion's does

**The lead** (`00-lead-directives.md`, 2026-11-18, "the slope ride undone"): "Samus should hit the slope and
transition into a running speed boost. Maybe we should undo that one", and, asked about the case where the spark's
direction is not held: "Fusion's rule exactly". So `spark_ride` (section 31) is removed with its check
(`samus-spark-ride-mars-demo`) and its two bytes of the late block (+0x0E, +0x0F free again); `samus-stairs-mars-demo`
judges Fusion's rule at 00-00's stairs again, as before section 31. At 07-20's mound her spark ends into a Speed
Booster run when RIGHT is held (VERIFIED, section 31: pose 3, speed 160) and bonks when it is not (pose 0x25 at
x 62), as Fusion's does at its own slopes.

## 33. Her Speed Booster run and a stored shinespark through the castle's area doors

**The lead** (`00-lead-directives.md`, 2026-11-18): "Can you make it so Shinespark charge and speed booster persist
when going through area transition doors?" **Reading:** the wooden doors beside the castle's transition rooms (not the
crossings to the station).

**What happened** (VERIFIED, 2026-11-18, MARS demo, a scratch walker over Aria's room request; 00-05's door beside
the transition room 00-04). The door holds the hero while it opens and closes. Aria gives the hero no keys while it
holds him (`SetPlayerInput`; she reads the player's keys since m5, so that she stands through scenes). Going in
(00-04, RIGHT): the 188 frames of the opening run no update of the hero, so her run waited there; Aria then walks her
5 frames, and the 40 frames of the closing run her update with no keys: Fusion skidded her (pose 0x1F) and the run was
gone. Going out (00-05, LEFT): the hold begins as she reaches the door (x 24) and her update runs with no keys for its
64 frames: the run was gone in one frame, and Aria's walk through the door took her out at walking speed. A stored
shinespark already lasted through both (157 frames left before, 155 after going in; 156 in 00-04 going out): it waits
under any hold since section 16 (`SPARK_HELD`).

**Now** (`src/samus/samus.c` `sm_update`, before her swap): while Aria holds her with no keys and Fusion has her
speed-boosting (`speedboostingCounter`, held at 1 through a shinespark too) or in a shinespark's poses (0x23-0x25), her
frame is not run, as on the door's own opening frames: the run, its speed and its counters wait and go on when Aria
gives keys again (its walk through the door, or the player's), and her last figure is drawn meanwhile. Any hold, not
only a door's: a scene that stops her mid-run lets her run on after it. RAM: the late block's +0x0E u16 frames waited
(`m3-heroes.md` 6).

Check `samus-door-boost-mars-demo` (new; `tools/emu_checks/samus_late.py`). VERIFIED (2026-11-18): in, 40 frames
waited, then running at 160 with the counter at 47 in 00-05; out, 65 frames waited at the door, then running at -160
with the counter at 18 in 00-04; store, 60 frames stored at x 200 of 00-04, 35 left once the door let her go in
00-05; no skid. Mutations: `ends` (`SM_MUT_BOOST_ENDS_IN_HOLD`): in standing at x 72, out at -90 with the counter 0;
fails. `spark` (`SM_MUT_SPARK_RUNS`): 0 left; fails.
Not covered: the crossings between the castle and the station (an engine handoff; her run is not carried there);
a sideways shinespark flown into a closed door (it ends on the door as on any wall, Fusion's rule).

## 34. The waterfall is one way without the requirements

**The lead** (`00-lead-directives.md`, 2026-11-18): "the waterfall needs to be a one-way passage if you don't have
the requirements. Currently I can't get back through from the other side".

The way into the Forbidden Area leaves 07-33 by its bottom-right door (07-27, then 10-07; section 3), so the far side
is the right. `waterfall_check` (`src/samus/samus.c`) now keeps, on every frame she is outside the push zone, which
side of its centre she stands on (WFALL+3 bit 0); when she comes into the zone from the far side she walks through,
with the Gravity Suit and a run or without; from the pool's side the rule of section 25 stands. The zone and its data
are Aria's (section 3); the far side being the right is this zone's (the only kind-2 zone in the castle).

Check `samus-waterfall-mars-demo`, extended: F, no suit, from the right side's ground (x 460) LEFT for 110 frames;
and B (the Gravity Suit and a Speed Booster run) now runs from the left side, RIGHT, since the right side no longer
asks for anything. VERIFIED (2026-11-18): F walked to x 307 with no throw; B passed to x 472, the counter on 90
frames; S and G still thrown back from the pool's side (x 344, 345). Mutation `bothways`
(`SM_MUT_WATERFALL_BOTH_WAYS`): F thrown three times, held at x 391-414; fails.
