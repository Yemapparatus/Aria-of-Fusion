# M14 SX: the SO-X ending (round R2, lane SX)

The lead's "larger idea" of 2026-11-21 (`00-lead-directives.md`, "the generator's eight questions; playtest notes; the
SO-X ending"), planned in `m14-randomizer.md` 8. Its base is round 5's Soma in the SA-X's place (`m12-sax-soma.md`,
`src/soma/mirror.c`; here "the SO-X", the lead's name for it).

**State (2026-11-22):** built and checked (section 5), on the resources granted the same day (section 6) and the
lead's answers to the seven questions (section 10). Checks `sox-steal`, `sox-reach`, `sox-lock-castle`, `sox-omega`,
`sox-omega-samus` (section 7). Spikes: `tools/spikes/sox/chaos.py`, `mimic_end.py`,
`omega.py`, `cells.py`; their outputs are in `build/sox/`.
Batch 16 (2026-11-27, lane M): the Mimic's freeze measured against the SA-X's, the steal's sound, Lightning Doll from
the SO-X's Core-X (section 15; check `mimic-freeze`; spike `tools/spikes/mimic16/freeze.py`).

Claims are tagged VERIFIED (measured or read here, how said), INFERRED or ASSUMED. Addresses are vanilla (Fusion USA,
Aria USA) unless marked.

## 1. What was asked

The lead's sequence, when Soma is the hero at go mode:

1. At the end of the mimic fight, the blue core X stuns Soma when he comes near. It takes all his souls with the
   animation Chaos's first phase uses, then leaves.
2. Soma has no soul use from then until the Omega fight.
3. At the Omega, the SO-X runs in where the SA-X would, attacks the Omega with Lightning Doll, and is swiped.
4. The SO-X bursts into all of Soma's souls, which fly back into Soma, and the Omega becomes vulnerable.

Lane GF owns the go-mode trigger. This lane owns the fight and everything after it, up to the Omega becoming
vulnerable.

## 2. Measured: Chaos's soul-steal in Aria

`tools/spikes/sox/chaos.py` runs the demo's image with the hero units. It starts New as SOMA (every soul), with his
red, blue and yellow souls worn. Aria's room request takes him into 11-20, and A is tapped through the scene. Every
frame it logs each entity slot's update (translated to vanilla Aria), his equipped bytes and his state. Every 6
frames it takes a screenshot and the OAM. It also reads cvaos `sub_080A20D0`, `sub_08044AA4` and `sub_08044BB4`
(VERIFIED unless tagged).

- **The steal is Chaos's intro, not a statue's spell.** Soma is held in his state 17 from the room's start until the
  fight begins (frame 342 of the run, his state 0). Meanwhile thirteen souls leave him, one every 8 frames, on frames
  139 to 235. Each flies to one of the three statues and ends there in a white ring. Screenshots:
  `build/sox/chaos-a/sheet_steal_z.png`.
- **Who makes them:** Chaos's first phase (slot 0x1B, `EnemyChaosUpdate` 0x080A4340, its intro `sub_080A20D0`).
  - Its counter (+0x0D) runs 0x29 to 0x95. Every 8 counts, `sub_08044AA4(target, his x, his y - 16, 0, colour)` is
    called.
  - The colour is (counter >> 3) mod 3: 0 red (statue +0x1C, the top one), 1 blue (+0x20, left), 2 yellow (+0x24,
    right). The souls are made red, blue, yellow, red, and so on.
  - At counter 0x51 each statue gets `sub_080A3D40` (its aura, entity `sub_080A3E04`, three of them made on frame 172).
  - Past 0xF9 the fight begins: bit 0 of 0x0200042C is cleared and Chaos's state goes to 1.
- **The soul** (`sub_08044AA4`, update `sub_08044BB4`) is the same entity as a soul an enemy gives him. Only its
  target differs.
  - It is drawn with Aria's common sheet (0x081C15F4) and its frames (0x0820ED60), animation 6, in its colour's
    palette.
  - It starts at his middle (his y - 16). It leaves heading at the target, turned -0x1000 plus up to 0x1FFF at random.
    When the target is the player (an enemy's soul) the turn is +0x3000 plus up to 0x3FFF: it leaves heading away
    from him.
  - Its speed starts at 3 px a frame and grows 0x1800 a frame, up to 8 px.
  - Every frame it turns toward the target by a step (`sub_0802D408`). The step starts at 0 and grows 0x2A a frame,
    up to 0x4000.
  - Every second frame it leaves a sparkle (`sub_08045B44`, particle kind 8). The sparkle moves at -1/4 of the
    soul's velocity, divided by 64.
  - It lives 200 frames, then 64 more.
  - When its 20 x 20 box (about its middle) meets the target, it makes the burst at the target (`sub_08045BC8`:
    animation 12, palette row 6, the white ring), plays song 0xBC, and goes.
  - This is the rule lane P measured for a canister's soul (`m8-soma-pickups.md` 16.1), number for number.
- **Measured timing:** the 13 flights took 13 to 21 frames (he stands between the statues). The 13 bursts lasted 16
  or 17 frames each. The last ended on frame 272. The colours' palette rows as drawn are Aria's 7 (red), 6 (blue) and
  8 (yellow) (`m8-soma-pickups.md` 16.1; INFERRED the same here: the same animation and table).
- **What it changes in him:** nothing. His equipped bytes (0x02013268-0x0201326D) are the same on every frame of the
  scene and the fight's first 1,150 frames. The statues' spells lock his souls later, while each casts: MP drained,
  `m7-sixth-report.md` 27. So Aria's "steal" is a picture. The lock is the statues' own.

## 3. Measured: the mimic fight's end (MARS base, Soma)

`tools/spikes/sox/mimic_end.py` uses the `soma-sax-monster` start: the samus-mode image on the bare MARS base, New as
SOMA, go mode poked, the Operations Deck (Main Deck room 13). The mirror comes. Its health is set to 0, Fusion's monster
follows, and his charged swing ends the monster. Then the Ice Beam Core-X's eye's health is set to 0, and it dies by
its own path (mf `BeamCoreXEye`: the shell goes and the core takes pose 0x5C). He is kept away while the core moves,
then approaches as described below. VERIFIED unless tagged:

- **The blue core X** is Fusion's Ice Beam Core-X (0xC2, mf `beam_core_x.c`).
  - Pose 0x5C turns it into an ability: no health, and it flies to `gAbilityRestingY/X` (IWRAM 0x030006A4 and
    0x030006A6) in pose 0x5D, flashing.
  - There it takes pose 0x37 (`BeamCoreXWaitToFlee`, only the Ice core) and flashes every 4 frames.
  - When the hero comes within 3 blocks across and 3 blocks up or down (`SpriteUtilCheckSamusNearSpriteLeftRight(192,
    192)`), it takes pose 0x38 (`BeamCoreXFlee`). It then moves 2 px a frame to the right with a float for 180
    frames, and goes.
  - On MARS, the flee's end calls `@SetSaxDefeatedFlag` (MARS address 0x0802DF90): story flag 8 (`SaxDefeated`) and
    the door unlock timer.
  - Measured: it rested at (1054, 891) sub-pixels, about 241 px above the arena's floor. Soma fell past it from above,
    and it fled on that frame (frame 407 of the run: x 864, y 1082, just inside the box). It went 180 frames later, and
    story flag 0x100 was set.
- **Its resting place is the room's Core-X target.** Room 13 holds a `PSPRITE_CORE_X_TARGET` (0x0E, mf `target.c`
  `TargetCoreX`) in sprite slot 0 at (1056, 896). It has no graphics and writes its place into `gAbilityRestingY/X`
  every frame. VERIFIED: the run's sprite list (slot 0, id 0x0E, the place) and mf `target.c` read.
  - The first version of this page called the place stale (left over from the last room with a target). That was
    wrong, from reading the room's spriteset only. The build's first try showed the error: a resting place written once
    was overwritten on the next frame.
  - **Without a jump high enough the hero never reaches it.** A new Soma's jump under it, from the floor, rose to
    y 1661, short of the 1083 needed, in 1,000 frames of tries. MARS's hatches stay locked until the flee's end, so he
    is shut in. **Re-measured after the lead's answer 4** (`sox-reach`, section 7): from the floor he needs Malphas's
    double jump to climb the low platform, the wall step and a middle platform; from a middle platform a plain jump
    reaches the core.
- **OBJ tiles and rows in room 13 from the core's making to its going:** the OAM named rows 0, 3 and 6 (his body, HUD
  and minimap), and the core's tiles 0x200-0x2EB with rows 8 and 9.
  - OBJ palette rows 13 and 14 held no colour. Row 15 held slot 7's own (the unused debug sprite's, as in every room:
    `m8-soma-pickups.md` 16.2).
  - Nothing named tiles 0x300-0x3FF.
  - The monster's 0x240-0x3FF and rows 9-12 are its own only while it lives (`m12-sax-soma.md` 3.1).
  - So 0x380-0x3FF (sprite slots 6 and 7) and rows 14 and 15 are free at the steal. INFERRED from this run and the
    reads.

## 4. Measured: the Omega fight's SA-X entry (MARS base, Soma)

`tools/spikes/sox/omega.py` uses the `soma-boss-omega` start: event 0x68, MARS's sub-event 0x9B, Main Deck room 4
walked into room 63, the husk woken, his swings until the swipe holds him. From the swipe it logs every frame. Frames
are counted from the swipe (VERIFIED, `build/sox/omega-a/`):

| Frame | What |
|---|---|
| 378 | Fusion's X (0x4D, `IceBeamAbility`) appears and enters (poses 1, 2) |
| 529, 589 | it floats before the SA-X (0x17), then turns into it with a mosaic (0x18) |
| 633 | the SA-X (omega) 0xC9 (`SaXOmega`): pose 0x59, forming from the X |
| 678, 714 | it falls (0x16), lands and stands (7, 8) |
| 738 | it runs (0x3F, 0x40) 30 frames, to x 1532 |
| 768-794 | it waits (0x41, 0x42), shoots (0x43, 0x44), then stands and shoots every 40 frames, running forward when the Omega steps back (0x45, 0x46) |
| 1091 | the Omega's swipe: pose 0x47, 0x48, thrown back to x 1492 |
| 1102, 1103 | it reverts to an X (0x49, 0x4A, mosaic); event 0x6A |
| 1146 | it is the X again (0x4D, pose 0x59, then 0x5C, 0x5D to its target) |
| 1322 | the lock 0 (he is freed), the X waits at (1374, 324) for him to jump into it (0x5E); absorbed: event 0x6B |

- **How the Omega and the SA-X meet** (mf `omega_metroid.c`, read). The Omega's reactions follow the SA-X's poses, not
  its shots:
  - When the SA-X reaches pose 0x45 the Omega screams (song 0x21A) and walks back.
  - It then sets the SA-X's work4 to 0x1A (the SA-X runs forward 26 frames), waits, and swipes.
  - On frame 3 of the swipe it sets the SA-X's pose to 0x47, shakes the screen and plays `SOUND_OMEGA_METROID_SWIPED_SAMUS` (0x2AF).
  - The SA-X's shots (`SSPRITE_SA_X_ICE_BEAM`) only vanish in ice debris where they meet it
    (`OmegaMetroidSaXIceBeamCollision`).
  - `OmegaMetroidKilledSaX` makes it vulnerable once the event is 0x6B.
- **OBJ while the SA-X is there** (the OAM every 4 frames, and the tiles changed since the swipe):
  - The SA-X's body: tiles 0x200-0x20D, row 8.
  - Its beam: 0x242 and 0x261, row 9.
  - The Omega: 0x280-0x3BF, rows 4, 5, 10, 13 and 14.
  - Slot 7: the escape's digits, 0x3C0-0x3EA, row 15 (MARS starts the countdown in this room).
  - His own: below 0x200.
  - From the swipe to the X's absorption only tiles 0x200-0x27F changed. Fusion's X and the SA-X load their pictures
    there (the husk's slots 0 and 1; the husk is gone once the Omega is out).
  - So the SA-X's own resources, while it is there, are **OBJ 0x200-0x27F and rows 8 and 9**. Nothing else is free in
    this room (as `m8-soma-bosses.md` 13.3 found for his hit effects).

## 5. As built (2026-11-22)

The resources of section 6 were granted on 2026-11-22 (`R2-ram.md`). It was first built on the recommended answers
to the seven questions; the lead's answers (section 10) then kept 1, 2, 3, 5 and 7, took away the moved resting place
(4) and the stored-record path (6). Section 10 says where each answer lives.

### 5.1 The steal (room 13, Soma the hero)

`src/soma/sox.c` `sox_core_x`, the Ice Beam Core-X's AI word (patch `sox-core-x`):

- **Samus the hero:** Fusion's `BeamCoreX`, nothing else.
- **The core's resting place is Fusion's own** (the lead's answer 4): the room's Core-X target's, (1056, 896).
  The first build moved it lower, above the floor's middle, and the lead turned that down: "Soma should be able to
  reach it just fine via the platforms in the middle of the room". Re-measured with `tools/spikes/sox/room13.py`,
  which reads the room's collision map from Fusion's RAM, and checked by `sox-reach`:
  - the floor's top is at y 1856, the low left platform (blocks 6-11) at 1600, the wall step (block 7) at 1472,
    the middle platforms (blocks 11-14 and 19-22) at 1152, and the core at (1054, 891);
  - his jump rises 52 px (feet to 1647 from 1855). From the floor that meets neither the core's near test nor the
    low platform, 64 px up;
  - with Malphas's double jump: the low platform (feet to 1508), then the wall step by a plain jump, then a middle
    platform by the double jump (a plain jump tops at 1263, short of 1152);
  - from a middle platform a plain jump toward the middle meets Fusion's near test, and the steal begins.
  - So **from the floor, where the fight leaves him, he needs Malphas's double jump** (or a higher rise: the
    Hippogryph or the Giant Bat, INFERRED, not run). Once he is on a middle platform he needs no soul. Note for the
    lead: the platforms are 64 px and more above the floor, beyond his plain jump.
- **The trigger is Fusion's own near test.** `BeamCoreX` runs. If it has just turned pose 0x37 into 0x38 (the flee),
  the core takes pose 0x39 instead. `BeamCoreX` has no case for 0x39, so Fusion leaves the sprite alone. The core is
  drawn steadily, with its Samus collision ignored.
- **The stun (question 3):** he stands frozen and loses no HP.
  - `struct Mx` +0 is set. soma.c then asks `mirror_slow_frame`, which answers "skip" on every frame of the steal, so
    his update and his animation stop. This is the gate the mirror's Chronomage uses for every other frame.
  - Aria holds him still through Chaos's intro too (his state 17, standing). Here he is frozen in whatever frame he
    was in, mid-step if he was walking. **Reading:** a frozen frame reads as a stun.
- **The souls (question 7):** `sox.c`'s engine.
  - 13 souls, one every 8 frames, in the order red, blue, yellow, starting 8 frames in. They leave from his middle
    (16 px above his feet).
  - Each flies on Aria's rule of section 2 to the core, starting turned -0x1000 plus up to 0x1FFF from the core's
    direction.
  - A sparkle (particle 8) every second frame of each soul.
  - At the core: Aria's burst (animation 12) and song 0xBC, through the mirror's song path on Fusion's group 5.
  - Drawn from Aria's data in the image: the 12 distinct cells of the three animations (`tools/spikes/sox/cells.py`),
    each put twice into OBJ 0x380-0x3FF over the first 3 frames, once with Aria's indices and once moved to 2-6.
  - Colours: Aria's row 7 (red) at its own indices and row 6 (blue, the burst) at 2-6 in Fusion row 15; Aria's row 8
    (yellow) in row 14. These cells use only indices 1, 8, 9, 10 and 15 (read from the ROM).
- **Then:** his souls are taken (5.2). The core takes pose 0x38 with its 180 frames and flees as Fusion's does. MARS's
  flag and the doors follow at its end. He moves again.
- **Measured** (`sox-steal`): the steal lasts 131 frames, with 22 OAM entries at most. Screenshots: `build/test/sox-steal/steal-*.png`.

### 5.2 No soul use until the Omega (the lock)

- **The bit:** Soma's record, status byte +8 (record +0x1A8), bit 1. `sox.c` `lock_set` sets it at the steal's end and
  clears it at the return's end. Each time it then writes REC to the kernel at once (hero.c `soma_hero_rec_commit`, as
  his menu does) and calls `sc_resolve`.
- **On the station (question 1):** `combat.c` `sc_resolve`, one marked block, makes his red, blue and yellow souls
  none while the bit is set.
  - His record keeps what he wears, so the souls come back as they were.
  - A blue soul that is out ends the next frame, as after a menu change.
  - His ability souls stay: back-dash, slide, double jump, kick, Hippogryph, Galamoth.
  - The yellow water souls (Undine, Skula) are yellow, so they are off.
  - The pause menu and the Doppelganger still change what he wears, but their change goes through `sc_resolve` and the
    lock again.
- **In the castle (question 2):** `src/aria/doppel.c` `aria_dg_hud`, one marked block run every frame of play, holds
  Aria's MP (0x0201327C) at 0 while bit 1 of `struct Dg` +0xF is set. That byte is his record's status byte +8 as the
  castle's boot read it, written back at every store. This is Aria's own Chaos rule (its statues drain his MP). His red
  and blue souls cannot be used, and his yellow soul stays.
- A death goes back to the last commit, bit and all, as everything else does.

### 5.3 The SO-X at the Omega (room 63, Soma the hero)

`src/soma/mirror.c` `soma_sox_omega`, the SA-X (omega)'s AI word (patch `sox-omega-sax`):

- **Samus the hero:** Fusion's `SaXOmega` (5.5).
- **Fusion's sequence is kept up to the SA-X's forming:** its X enters, floats, and turns into it with the mosaic. In
  this story that X is the core that fled with his souls.
- **From the SA-X sprite's first frame (pose 0x59) the sprite is the SO-X.** Fusion's poses are kept, rewritten in C
  with the same numbers and timing, because the Omega reacts to them: it screams at 0x45, steps back and sets work4
  0x1A, then swipes and sets 0x47.
- **The poses, in order:**
  - 0x5A: forming, 16 frames, from white to its colours, where Fusion's mosaic counts 16.
  - 0x16: falling with Aria's gravity, 1.125 blocks lower than the X, as `SaXOmegaInit` places it.
  - 8: standing, 24 frames.
  - 0x40: walking toward the Omega, 30 frames, at his walk (1.5 px a frame; the SA-X runs about 1.6).
  - 0x42: 16 frames.
  - 0x44: its first Lightning Doll; when the throw's picture ends, 0x45.
  - 0x46: walking on while the Omega's work4 counts, then another doll every 40 frames, the first after 50.
  - 0x47/0x48: swiped. Thrown back 4 px a frame in his air knockback picture until it lands.
- **Its picture:** his body, recoloured red as the mirror's, in OBJ 0x200-0x23F with row 8 (the SA-X's own). It uses
  the mirror's frame copy, colours and drawing, with the mirror's `struct Mir` as its state: the mirror is long over by
  then. `gSaXData.screenFlag` is kept 0, so Fusion draws nothing of the SA-X.
- **Lightning Doll** (byte 45) is thrown through lane O's owner record, as the mirror throws its red souls:
  - reds.c's `K_DOLL` on Aria's numbers (16 px before it and 28 px up, its growing box, songs 0x1A9 and 0xE9);
  - its tiles at OBJ 0x240 (0x240-0x25C and 0x260-0x27C, the SA-X's beam tiles), row 9, matrices from 17 (unused: the
    doll is flipped, never turned);
  - its hit function hurts nothing. The Omega is immune until 0x6B, as it is against the SA-X's beam.
  - No `SSPRITE_SA_X_ICE_BEAM` is made, and none of the SA-X's sounds play.

### 5.4 The burst and the return

- **After landing (0x48), pose 0x4A:** the event goes to 0x6A, as Fusion's revert sets it. The SO-X turns white for 8
  frames.
- **Then 0x4B:** its body is gone. 13 souls leave its middle, one every 8 frames, red, blue, yellow. Each flies on
  Aria's rule into him (heading away first, +0x3000 plus up to 0x3FFF, then turning in), with its sparkles. Each ends
  in a burst at him and song 0xBC. They are drawn in OBJ 0x200-0x27F with rows 8 and 9, the SO-X's own and free once
  it has burst.
- **When the last soul is in, what Fusion's X does when absorbed:**
  - the pose lock is cleared, and soma.c `omega_frame` stands him up;
  - the event goes to 0x6B, and the music fades;
  - Fusion's own `SpriteUtilHealSamusOfOneTank` runs 42 times, the X's frames of being absorbed, which fills Fusion's
    energy.
    - **Measured:** without this heal his own HP was full, but the Omega's later holds counted no frees, because they
      count only while Fusion's energy is 99 or more (`omega_frame`, `OMEGA_LOW`). `soma-boss-omega`'s fight could not
      be won: 80 holds in 6,000 frames, no hit.
  - his souls are his again: the bit is cleared and `sc_resolve` runs;
  - the sprite goes.
- **Then:** `omega_frame` gives his HP and MP back, as before. Fusion's `OmegaMetroidKilledSaX` lifts the Omega's
  immunity and plays its music.
- **Measured** (`sox-omega`): from the SO-X's coming to its souls' end, 1 frame of 646 missed (Fusion's 8-bit counter); with Samus, Fusion's own
  SA-X missed 0 of 513 (`sox-omega-samus`).
  The return lasts 171 frames.

### 5.5 With Samus as the hero

- Fusion's and MARS's own, unchanged: the core's flee and the Omega's SA-X, its Ice Beam and its X (`sox-omega-samus`).
- **Questions 5 and 6** (the lead, 2026-11-22): no swap between the mimic fight and the Omega. Lane GF builds that
  rule (world flag bit 3 blocks Swap until the Omega), so the hero of the one is the hero of the other. The SO-X comes
  whenever Soma is the hero at the Omega, and no case of Samus at the Omega with his souls taken is needed. The
  first build's `sox_stored_return` is gone.

### 5.6 Code

- `src/soma/sox.c` (new): `struct Sox`, the soul engine, `sox_core_x`, the lock, and the draw and
  VBlank entries.
- `src/soma/mirror.c`:
  - `soma_sox_omega` and the SO-X's drawing and VBlank;
  - `struct Mh` +0xE (the act: 1 the steal, 2 the SO-X, 3 the return);
  - `mirror_song`;
  - one test at the top of each of `mirror_draw`, `mirror_transfer` and `mirror_slow_frame`.
  - `struct Mh` +1 is 3 while an act runs, so that `soma_gfx.c`'s hooks call `mirror_draw` and `mirror_transfer`
    (they test +1). Every other hook of the mirror's wants +1 to be 1, so 3 changes nothing there (read: boss.c, life.c,
    soma.c, combat.c). `combat.c`'s picture-slot rule then counts sprite slot 6 as taken for his pictures while an act
    runs, which suits the steal.
- `src/soma/combat.c` `sc_resolve`: the lock (one block). `src/aria/doppel.c` `aria_dg_hud`: the castle's lock (one
  block).
- `src/soma/symbols.txt`: `sa_BeamCoreX`, `sa_SaXOmega`, `sa_EventCheckAdvance`, `sa_FadeMusic`,
  `sa_SpriteUtilHealSamusOfOneTank`. The three routines are the same bytes on vanilla and
  MARS (`patchspec.py guard`), or MARS edits them in place behind the same entry (the heal's missile part).

## 6. Resources (granted 2026-11-22, `R2-ram.md`; also in `m3-heroes.md` 6)

| What | Where | Use |
|---|---|---|
| Fusion patch site, word, every base | 0x0879A5A4 (the Ice Beam Core-X's AI entry; word 0x0802EAA1 on vanilla, mars and mars-demo) | `sox-core-x` -> `sox_core_x` |
| Fusion patch site, word, every base | 0x0879A5C0 (the SA-X (omega)'s AI entry; word 0x0801B9A1) | `sox-omega-sax` -> `soma_sox_omega` |
| Fusion EWRAM | 0x02019E00-0x02019FBF: `struct Sox`, 0x198 bytes used (+0x198-+0x1BF free) | the souls of the steal and the return |
| Fusion EWRAM (this lane's own) | `struct Mir` (0x02019C00-0x02019DFF), the mirror's | the SO-X's state at the Omega (the mirror is over by then) |
| Fusion IWRAM (this lane's own) | `struct Mh` +0xE (0x03006C4E, its padding); +1 set to 3 during an act; `struct Mx` +0/+1 during the steal | the act; the hooks; the stun |
| Soma's record | status byte +8 (record +0x1A8), bit 1 | his souls taken |
| OBJ tiles and rows, room 13 | 0x380-0x3FF, rows 14 and 15, during the steal only | the steal's souls |
| OBJ tiles and rows, room 63 | 0x200-0x27F, rows 8 and 9, while the SA-X sprite lives with Soma as the hero | the SO-X, its doll, its souls |
| Shared files | `combat.c` `sc_resolve` (one block); `src/aria/doppel.c` `aria_dg_hud` (one block, the castle's lock) | |
| Moved | the `soma-sax` checks' canary: 0x02019E00-0x02019FFF -> 0x02019FC0-0x02019FFF (past `struct Sox`); it still fails on a write past either struct | |

**That nothing else holds the OBJ ranges then and there** is a step of the checks. `sox-steal` checks it on every 4th
frame of the core's rest and every frame of the steal. `sox-omega` checks it on every 2nd frame from the SO-X's
coming to its souls' end. No OAM entry names those tiles with another row, or those rows with other tiles. See section
7.

## 7. Checks and mutations (`tools/emu_checks/sox.py`; each run here, VERIFIED)

| Check | What it proves | Mutations (`SOX_MUTATE`), each run and failing where said |
|---|---|---|
| `sox-steal` (MARS, about 25 s) | rest at Fusion's own place (1057, 894); from a middle platform (880, 1151) a jump toward it begins the steal; the stun (his place unchanged and his update skipped on all 130 frames after the first); 13 souls made and arrived, 13 bursts and songs, no timeout; each soul's speed and turn on each frame Aria's rule; entries in 0x380-0x3FF rows 14-15 seen, nothing else naming them; the flee, MARS's flag 8; the lock (the record's bit, his live souls 0 while the record keeps 3, 3, 2, UP+B throws nothing; before the steal UP+B threw); the canary | `steal` (SOX_MUT_NO_STEAL) fails stun and souls; `lock` (SOX_MUT_NO_LOCK) fails lock alone |
| `sox-reach` (MARS, about 25 s) | the lead's answer 4: the core rests at the room's target's place; hop by hop (each from a standing start): no soul, the floor's jump meets no near test (top 1647) and misses the low platform; Malphas: the low platform (1599); a plain jump: the wall step (1471); no soul: not the middle platform (top 1263); Malphas: the middle platform (849, 1151); no soul: from it a jump begins the steal (pose 0x39) | `moved` (SOX_MUT_REST_MOVED: the first build's place) fails rest and floor_jump (his jump from the floor then meets it) |
| `sox-lock-castle` (about 15 s) | the castle (the demo image, New as SOMA): with bit 1 in `struct Dg` +0xF his MP 0 within a frame and for 120 frames (80 before), back (4) once it is gone | `castle` (ARIA_MUT_SOX_NO_LOCK) fails |
| `sox-omega` (MARS, about 30 s) | the SO-X drawn (235 of 236 of its frames, row 8 red), screenFlag 0, no Ice Beam made, 5 dolls thrown (`K_DOLL` on 60 frames, its entries from 0x240 row 9), swiped (frame 1077 after the hold; Fusion's SA-X's was 1091); nothing else in 0x200-0x27F, rows 8-9; the return (13 made and arrived, 33 entries at most); the event 0x6B, the lock cleared, the Omega vulnerable at once, no X left, Fusion's energy at its maximum; his record's bit clear, his souls 3, 3, 2, UP+B throws | `omega` (SOX_MUT_OMEGA_OLD) fails drawn, doll and return; `return` (SOX_MUT_NO_RETURN) fails souls alone; `heal` (SOX_MUT_NO_HEAL) fails vulnerable |
| `sox-omega-samus` (MARS, about 30 s) | New as SAMUS: Fusion's SA-X for 513 frames with screenFlag 2, its Ice Beam, then its X and the event 0x6A; no act of ours | (pass-through: the word calls Fusion's own) |

Existing checks changed:
- `soma-boss-omega` and `soma-boss-omega-vanilla` (lane B's): their absorb step takes the SO-X's souls for the X
  when the event is 0x6B before any X waits. No X may be left. Both PASS on this code.
- `soma-sax-omega` (`m12-sax-soma.md` 16.7): its image is built with `SOX_OMEGA_OFF`, Fusion's SA-X for Soma, so the
  16.7 path (Fusion's own SA-X drawn while he is the hero) stays checked. PASS.
- `soma-sax`: the canary moved (section 6). PASS.

## 8. What it means for the logic (to the generator, through lane GF)

The coordinating session routes this note to the generator through lane GF, which owns the go-mode trigger and the
world flags.

- After the steal, Soma has no red, blue or yellow soul until the Omega's return. The way from the Operations Deck
  through the destruct sequence to the Omega must not need one when Soma is the hero there. That rules out the Giant
  Bat's flight, Black Panther, and the water souls Undine and Skula.
- His ability souls stay, with question 1 answered as recommended.
- **Reaching the core** (the steal's trigger), from the arena's floor where the fight leaves him, needs Malphas's
  double jump (`sox-reach`): the low platform, the wall step, a middle platform. A higher rise (the Hippogryph, the
  Giant Bat) is INFERRED to do too. The same climb is likely what leaving the room asks of him (its exits are at
  the middle platforms' height or above, `room13.py`'s map; ASSUMED, not walked).
- **Since the lead's answer 11 (12.1)** the core rests low enough to reach from the floor when he owns neither Malphas
  nor Hippogryph, so reaching it needs nothing of him. The logic's climb (`world.py` `SOMA_CORE_X_CLIMB`, the
  Hi-Jump) still asks one of them: stricter than the game, never too lenient. Whether to drop it is lane GF's (told
  to the coordinating session, 12.1). Leaving the room afterwards is unchanged (ASSUMED as above).

## 9. Not done

- The castle's lock was checked with the bit poked into `struct Dg` +0xF. It was not checked through a real crossing
  after the steal. The record-to-`struct Dg` path is lane C's, checked by `soma-charge-keep`.
- The vanilla Fusion base's own go mode with Soma was not run to the core. The Omega was run on vanilla
  (`soma-boss-omega-vanilla`).
- The SO-X's sounds are those of its doll and its souls. Its landing and walk play nothing.
- No playtest by the lead yet.

## 10. The lead's answers (2026-11-22, `00-lead-directives.md` on m1, 4fc5251)

Each answer's effect sits in one place, so a different answer is a small change.

1. "Yes": his ability souls stay; red, blue and yellow are locked (Undine and Skula are yellow).
   *Where:* `combat.c` `sc_resolve`, the marked block. As built.
2. "Yes": locked in the castle too, by Aria's Chaos rule (his MP held at 0).
   *Where:* `src/aria/doppel.c` `aria_dg_hud`, the marked block. As built.
3. "Correct": the stun does no damage. He is frozen in place, his update stopped.
   *Where:* `sox.c` (`MX_SLOW` at the steal) and `mirror.c` `mirror_slow_frame`'s first test. As built.
4. "Soma should be able to reach it just fine via the platforms in the middle of the room": the resting place is
   Fusion's own; the first build's move is gone. Re-measured (5.1): from a middle platform he needs no soul; to
   climb from the floor onto one he needs Malphas's double jump (`sox-reach`). This is for the lead to know: the
   platforms are beyond his plain jump.
5. "You shouldn't be able to swap characters between the SA-X/SO-X and Omega fights": lane GF's rule. The SO-X
   comes when Soma is the hero at the Omega.
   *Where:* `mirror.c` `soma_sox_omega`.
6. "See answer to 5": nothing needed. The stored-record path is removed.
7. "Mimic chaos intro behavior": 13 souls, red, blue and yellow in turn, as built.
   *Where:* `sox.c` `SX_N`.

## 11. The playtest image (2026-11-22, for the lead)

The coordinator, for the lead: Soma a short walk before the mimic fight (room 13) with go mode met; red, blue and
yellow souls equipped, Malphas among his souls; the MARS demo base with the hero units; `make demo`'s and the other
standard images unchanged.

- **Build line: `make sox-playtest`** (`Makefile`; `SOX_SOULS`, default `46,3,7`). It runs `make demo-mars` with no
  define and no other option and copies its image to `build/sox-playtest/aria-of-fusion-sox.gba`. Beside it,
  `aria-of-fusion-sox.sav` is a station save made on that image by `tools/gomode_save.py --demo --souls 46,3,7`, and
  `aria-of-fusion-sox.zip` holds both (9.4 MB). No image is changed: this one is byte for byte `make demo-mars`'s, the
  one `heroes-mars` tests. VERIFIED: SHA-1 fc4183fb506dc6a8aee826e6d25b1032bafba8f2 from `make demo-mars` on c108d3a,
  equal to `image_sha1` in `build/test/heroes-mars/summary.json` from this branch's suite.
- **The save** (`gomode_save.py --demo`; the rest of what it gives is in `m12-sax-soma.md` 15.3-15.5). One tracer
  session from a blank chip runs these steps:
  - FILE 1, NEW, SOMA: the castle corridor 00-00, every soul owned.
  - The heroes check's walk (session M): the statue of 00-36 and its save, then back into 00-04.
  - Given into Aria's player block: the full save (every soul, weapon, armour, accessory and item, and the six
    ability souls switched on, Malphas among them), level 30, the best gear (Death's Sickle, Demon's Mail, Satan's
    Ring), the charged swing (what ends the monster: `m12-sax-soma.md` 15.2), and his souls **Valkyrie (red),
    Black Panther (blue) and Succubus (yellow)**.
  - LEFT out of 00-04 onto the station (Sector 1 room 41). MARS's major and minor locations and its security levels
    are set.
  - Main Deck room 44, the Operations Deck's save room, two doors from room 13 through the recharge room 81: onto its
    pad, and the station's own save.

  Go mode is the MARS demo seed's own (its required Metroid count is 0: `m12-sax-soma.md` 15.1). Nothing is poked
  for it.
- **Why these souls:** each is visibly gone under the lock: Valkyrie's summon (UP+B), Black Panther's sprint (R
  held) and Succubus's HP on each hit. The mirror takes the set he wears when it comes (`m12-sax-soma.md`), so it
  fights with them too. He owns every soul, so the lead can change them in his menu before the fight.
- **Its check (the tool's Session C), VERIFIED on this image on two runs** (`build/gomode-save/result.json`):
  - Continue on the screen brings Soma into room 44 with his record as saved: every soul, weapon, armour, accessory
    and item, level 30's figures, his gear and the unit's ATK, DEF, STR and INT from it.
  - His souls are 46, 3, 7 in his record and in his live state (`souls_ok`). Malphas is switched on in his record,
    and his double jump is on in his live abilities (`malphas_ok`).
  - His EQUIP menu holds the nine extras.
  - RIGHT takes him through room 81 into room 13, where the SA-X boss is waiting (pose 0x42). Put on the top-left
    ledge, he is taken by the mirror 93 frames later.
  - No title, logo or file-select frame appeared on the way (adventure_play's judge).

  The .sav was the same byte for byte on both runs: SHA-1 78a043600798f070c5f5349baaeed4f08a9b14d2.

**How to play it.** Keep the .gba and the .sav side by side under the same name (mGBA loads the .sav that sits
beside the ROM). Power on, then:
1. At the title, press START. On the files, press A on FILE 1, then A on Continue.
2. Soma stands on room 44's save pad. Step off it first: START on the pad is not his menu.
3. Go RIGHT through the door and the recharge room into the Operations Deck. He comes in at its floor; the SA-X wakes
   when he is up on the top-left ledge, so climb there.
4. Then come the mirror, the monster (the charged swing ends it) and the core at rest. The core sits above the
   middle platforms: climb onto one from the floor with Malphas's double jump, and a plain jump from there reaches
   it (5.1). That is the steal.
5. Then the lock, the way on to the Omega by MARS's own route (the operations room, the docking bay), the SO-X, the
   swipe, the burst and his souls back.

**Not in this image, and not checked here.**
- It holds R1 (the integration branch m1 as R2 began, 5830d00) plus this lane's three commits, and none of the other
  R2 lanes' work. In particular lane GF's rule that no swap is offered between the mimic and the Omega (the lead's
  answer 5, section 10) is not in it: a station's swap offer still stands between the two fights.
- The image is the MARS demo's, with no ship departure (`--ship-depart` belongs to the playtest mode). What plays
  after the Omega's death with Soma in this image was not run. ASSUMED: Fusion's own ending, as in every MARS demo.
- On this image only the start was checked (Session C). The steal, the lock and the Omega with the SO-X were checked
  on the bare MARS base, in the images section 7's checks build (`make samus-mode`'s options). INFERRED the same
  here: the code is the hero units', and the two bases' Fusion code differs only by the seed.
- The walk from room 13 to the Omega as Soma was not run by any check of this lane (the checks set event 0x68 and
  load the room). The lead played it as Soma on the playtest image before (`m8-soma-bosses.md` 13).

### 11.1 The same save on the playtest mode's image (2026-11-22, the lead: "the save from just before the SO-X fight")

The lead asked for the whole sequence with the ship after the Omega, on lane I's integrated R2 batch 2 (9fda06c,
fast-forwarded into this branch).

- **Build line: `make sox-playtest-mode`.** It runs `make samus-mode` unchanged (SHA-1
  5987797c0811681af0870dc356a18154ecb81115 at 9fda06c; with section 12's changes on lane I's aaa808d, at 26a0001,
  19bcde52c24b317037aa78774fedf3294dc65274, the same .sav and its Continue check passing on it) and copies the image to
  `build/sox-playtest-mode/aria-of-fusion-sox-mode.gba`. Beside it, `aria-of-fusion-sox-mode.sav` is
  `tools/gomode_save.py --souls 46,3,7`'s save: the tool's own way (Mina's question to the station), the same full save,
  level, gear and souls as in 11, and room 44's station before the mimic fight, with nothing stolen. A zip holds both.
- **Go mode** is the playtest mode's own: lane GF's `fusion_goal_required` (`m14-goal-station.md` 2). This image has
  no seed and no Graham requirement.
- **After the Omega** the ship plays the flight: the station falls onto SR388, and the landing is the castle's 05-07
  (`m14-goal-station.md` 5; `--samus-mode` implies `--ship-depart`).
- **Its check, VERIFIED on this image on two runs** (the .sav's SHA-1 both times
  8132ca3c98bbcf76181b6fa53fbb59441110e215): the same Session C as in 11, every item holding:
  - Continue brings Soma into room 44 with his record as saved.
  - His souls are 46, 3, 7 in his record and his live state, and Malphas's double jump is on.
  - He walks 44, 81, 13; the SA-X boss is waiting, and the mirror takes it 93 frames after the ledge.
  - No title, logo or file-select frame appeared.
- **Also on 9fda06c, VERIFIED:** `sox-steal` and `sox-omega` PASS (`test_emu.py`, the two alone). No full suite was
  run here.

**From power-on to the Omega.**
1. At the title, press START. On the files, press A on FILE 1, then A on Continue.
2. Step off room 44's pad. Its station still offers Save / Swap / Cancel, because the mimic is not beaten yet; stay
   Soma for the SO-X.
3. Go RIGHT through the recharge room 81 into the Operations Deck (room 13) and climb to the top-left ledge. Then come
   the mirror, the monster (the charged swing), the core at rest, the climb to it (Malphas from the floor) and the
   steal. From the steal on his red, blue and yellow souls are refused.
4. From the mimic's defeat (MARS's `SaxDefeated`) no Swap is offered (lane GF, `m14-goal-station.md` 8). Stations
   still save until the destruct sequence.
5. Through the Operations Deck's top-left door, the Operations Room (Main Deck room 82) and its pad: "Orbit change
   implemented. Escape the station." (event 0x67). This is the destruct sequence: from here no save and no swap until
   the Omega is defeated, and every elevator, tube and passage brings him back (only the Main Deck can be walked).
6. Then to the docking bay. MARS's **countdown starts at the door into the Omega's room (Main Deck room 63): 3
   minutes** (`m8-soma-bosses.md` 13.3). Inside it come the Omega, the SO-X, its swipe, the burst and his souls back,
   then the Omega's kill and the ship.

**Not run.**
- No check walks from room 13 to room 63 after the steal, through the Operations Room's pad and the docking bay. The
  checks set the event and load the room; the lead played that way as Soma before the SO-X existed.
- The steal and the Omega were run by their checks (with their pokes), not from this save.
- The SO-X's part of the countdown was not measured against the timer. INFERRED short: its body was drawn for 236
  frames in `sox-omega`, about Fusion's own SA-X scene.
- The flight and the landing after an Omega beaten by Soma: lane GF's `goal-flight` runs them, not with this save.
- This branch's full suite at 9fda06c: lane I's to run.

## 12. The lead's answer 11 and two notes from the first SO-X file (2026-11-22, `00-lead-directives.md` on m1, 2c4d5cd)

The lead: "11: Yes" (the mimic room), and two notes:

> The second phase monster gets some odd graphics at the top of its head when hit
>
> Make the Omega Metroid weak to all soul abilities, so that the Mimic using Lightning Doll is consistent

### 12.1 The core rests low when he cannot climb

**The rule.** When Soma starts the mimic fight owning neither Malphas nor Hippogryph, the blue core X rests low enough
to reach from the floor; otherwise it rests at Fusion's own place (5.1, the lead's answer 4).

- **What counts.** The souls he owns, as the logic counts them. Lane GF's climb requirement (`world.py`
  `SOMA_CORE_X_CLIMB`, the Hi-Jump) is Malphas, Hippogryph or the Giant Bat. The Giant Bat is a blue soul that the
  steal takes, so it does not count.
- **What is read.** His record's owned nibbles of Aria's ability souls 2 and 4 (player block +0x136). An owned soul
  counts whether it is switched on or not, since he can switch it on in his menu.
- **When it is read.** While the core goes to rest (poses 0x5C and 0x5D), which is still the fight. Nothing he owns
  can change between the fight's start and then: the doors are shut and the arena has no pickup. INFERRED equal to
  reading it at the start.
- **The low place** is (1100, 1679): 3 blocks less a quarter above his feet on the floor, above the arena's middle.
  This was the first build's place (aeb98dc). Fusion's own near test (3 blocks both ways) is met when he walks under
  it.
- **How it is set.** The room's target sprite writes Fusion's own place every frame; `sox.c` `sox_core_x` writes the
  low place over it on each frame the core goes to rest (`gAbilityRestingY` and `X`, symbols back in `symbols.txt`).

Checks (`tools/emu_checks/sox.py`), VERIFIED on this branch:

| Check | Case | Result | Mutation that fails it |
|---|---|---|---|
| `sox-rest` A | owns neither | rests at (1102, 1674); walking under it on the floor begins the steal | `neverlow` (SOX_MUT_REST_NEVER_LOW): rests at (1054, 891), not met |
| `sox-rest` B | owns Hippogryph alone | rests at Fusion's place; his floor jump does not meet it | `moved` (SOX_MUT_REST_MOVED, low whatever he owns): rests low, met |
| `sox-reach`, `sox-steal` | own Malphas (`to_core` now gives it) | Fusion's place, as before | `moved` fails `sox-reach` |

**For the logic** (section 8): reaching the core now needs nothing. The climb requirement in the logic is stricter
than the game, and dropping it is lane GF's decision.

### 12.2 The monster's head

**Cause** (VERIFIED, `tools/spikes/sox/monster_head.py` and `sox-monster-head`):

- Fusion's SA-X monster (0xC1) is not in the Operations Deck's sprite set. Its sheet is 0x4000 bytes (read in both
  ROMs' `sSpritesGraphicsLength`: all eight graphics slots), loaded from its graphics slot 0.
- Over its animation it draws from OBJ tiles 0x212-0x3FE (palette row 8).
- `combat.c` `gs_set_free` counted only the room's set, where the SA-X boss holds two slots. So it took slot 7 as
  free.
- The element hit effect of each charged swing on the monster (`elemfx.c`) wrote its frame into slot 7's tiles
  0x3C8, 0x3C9, 0x3E8 and 0x3E9. Those tiles are part of the monster's head.
- Fusion copies a sheet once, so the tiles kept the effect's pixels after the effect ended: yellow specks at the top
  of its head from the first hit on.

**Repair** (`combat.c` `gs_set_free`): every live primary sprite whose id the room's set does not hold now counts its
own sheet from its graphics slot (SpriteData +0x1F), as the set's entries do. While the monster lives no slot is free,
so the element effects, the LEVEL UP sign, the bonk pieces and the axe have no slot there. They are dropped, as
anywhere with no free slot. Hits on the monster therefore show no element effect.

**Check `sox-monster-head`**, VERIFIED:
- Two charged swings hit the monster (health 600, 498, 396).
- No tile it draws from changes (counted over its whole animation, 401 tiles), and its row 8 does not change.
- No effect is drawn while it lives (2 dropped).
- Mutation `sheets` (SOMA_MUT_SHEET_SLOTS_OLD) fails it: those four tiles change, and 2 effects are drawn.
- Looked at: `before-zoom.png` and `after-zoom.png` (build/test/sox-monster-head/). With the mutation, the head
  carries yellow specks after the hits; with the repair it is as before them.

### 12.3 The Omega hurt by every soul

**Before the change** (VERIFIED, `sox-omega-souls` with mutation `omegasouls`, and `tools/spikes/sox/omega_red.py`).
After the X the Omega's weakness is the beam's alone (boss.c, round 5), and each attack passes its own weakness bits
to `combat.c` `attack_box`:

| Attack | Weakness bits it passes | Hurt the vulnerable Omega before | After the change |
|---|---|---|---|
| his swing (weapon) | the beam's, every weapon | yes (15 a hit, measured) | yes, unchanged |
| a red soul (thrown, `reds.c` kinds, Mandragora's and Bomber Armor's blasts) | the missile's (the blasts the power bomb's) | **no** (the bone through its box: 0; Lightning Doll: 0) | yes (the bone 16, Lightning Doll 17) |
| a blue soul (`sc_blue_box`, `blue_touch`: Buer, the guardians, Shadow Knight) | `WEAK_ANY` (the beam's among them) | yes (Buer 17) | yes, unchanged |
| the dive kick (Kicker Skeleton's) | `WEAK_ANY` | yes (INFERRED from the bits; not run) | yes |
| a yellow soul | no hit of its own: Dead Warrior makes a swing the red soul's throw, Succubus heals on his hits | through the red throw: no | through the red throw: yes |

**The change** (`combat.c` `attack_box`, beside lane S's rule for the mirror): every soul attack that meets the Omega
(0xC3, its primary) once its immune bit is gone hurts it as his swing does. Each attack keeps its own worth on the
bosses' scale. Before the X nothing of his or hers hurts it, as before. The SO-X's Lightning Doll against the Omega
(5.3) is thus one of the attacks that would hurt it if it were his.

**Check `sox-omega-souls`** (VERIFIED):
- After the SO-X, with the Omega vulnerable, four attacks each took health from it: his swing 15, the Skeleton's
  bone 16, Lightning Doll 17, Buer 17.
- He is held on the floor before it, with tries at a few distances, because the Omega's box is 45 to 89 px above his
  feet.
- Mutation `omegasouls` (SOMA_MUT_OMEGA_SOULS_OLD) fails it on the bone and the doll (0 each); the swing and Buer
  hurt it there too.

**Not run:** every one of the 55 red souls and 24 blue ones on the Omega. They share the one path (`attack_box`),
so INFERRED the same. The dive kick was not run either.

## 13. Batch 14: the lead's playtest notes of 2026-11-26 (`00-lead-directives.md` on m1, 183999e)

The lead: "The Mimic Soma needs way more health and a bit less strength"; "Make Yakuza weak to fire (I assume Nettori
already is, but if not, them too) All bosses should have the same weakness as the rest of their sector enemies";
"Ridley let me go after grabbing me (Soma) and I zipped through the wall and out of bounds". Built on m1 at 183999e.

### 13.1 The Mimic Soma: far more health, a little less strength

**Before** (VERIFIED, `tools/spikes/sx14/mimic_len.py` on `make sox-playtest-mode`'s pair: the lead's playtest save,
level 30, Death's Sickle, his 668 HP, ATK 200, DEF 84):

- Its health was Fusion's SA-X boss's, 350 on both bases (sPrimarySpriteStats; Samus's missile takes 10, so 35 of
  hers).
- Its figures are his (12, m12-sax-soma.md): its swing worth his 200, costing him 2 × 200 − 84 = **316** a hit.
- His side: four of his swings (100 each, his figure / BOSS_DMG_OUT_K 2) killed it, **483 frames** after it came
  (its hits on him held off).
- Its side: standing still he died to **three** hits in **246 frames** (about 4 s).

**Proposed and built** (numbers.h, PROVISIONAL for the lead, **Reading**):

- **Health:** when it takes the SA-X, `MIMIC_HITS` (14) of his ordinary swings on it (its swing's figure, his, / 2),
  never less than Fusion's 350 (`mirror.c` `begin`; its most health, struct MBlue +0x18, the same). Chosen so that
  the fight is a number of his swings, whatever his gear: the mimic copies his strength already. 14 is about Samus's
  own count with super missiles (350 / 30, 12), and 3.5 times what the lead met.
- **Strength:** every hit of its own on him (its swing, its souls, its body's touch: `mirror_raw`) is worth
  `MIMIC_STR_NUM / MIMIC_STR_DEN` (3/4) of its figure. 4/5 would leave the lead's case at three hits (2 × 160 − 84 =
  236, 708 > 668); 3/4 makes it four.

**After** (VERIFIED, the same spike on the new image, 2026-11-26):

| | Before | After |
|---|---|---|
| Its health (the lead's save) | 350 | 1,400 |
| His swings to kill it | 4 (483 frames) | 14 (963 frames, about 16 s) |
| Its swing's cost to him | 316 | 216 |
| Its hits to kill him, standing | 3 (246 frames) | 4 (306 frames) |

For a weaker Soma the health rises less: a new Soma with Durandal (figure 68) meets 476 (VERIFIED, `soma-sax-mimic`);
the Knife's figure would leave it at Fusion's 350 (INFERRED).

**Check `soma-sax-mimic`** (VERIFIED): with Death's Sickle its health on coming is 980 (14 × 140 / 2) and its most the
same; with Durandal 476, and its swing on him is recorded at 51 (3/4 of 68), costing 91. Mutation `mimic`
(SOMA_MUT_MIMIC_OLD) fails both (350; 68). The soma-sax checks now ask for the scaled figure (`soma_sax.py`
`mimic_fig`); `soma-sax-knock`'s big hit takes his most HP from the flinch's cost (128 for 33), since 160 no longer
made 3/4 of the Broadsword's swing a big one.

### 13.2 Every station boss weak as its sector's enemies

**Yakuza's fire, measured in its own fight** (VERIFIED, `tools/spikes/sx14/boss_el.py`: soma-boss-yakuza's session with
Laevatain, then the Broadsword):

- Laevatain's charged swing on Yakuza's open mouth was a weakness hit: owner 0x51, its row Fire and Holy, ×2, effect
  index 2, the fire song (0xA1); 225 in one hit, against the Broadsword's 45 (no weakness).
- So Yakuza **was already weak to Fire** (the lead's table of 2026-11-19), in the table and in the fight.
- **But no fire effect is drawn on it:** in Yakuza's room no sprite graphics slot is free, so every hit effect there is
  dropped (struct Efx made 0, dropped 1 for each hit). That was so before 12.2's slot rule too (the same run with
  SOMA_MUT_SHEET_SLOTS_OLD: dropped). INFERRED: this is why the lead saw no fire weakness.

**The rule built** (`elements.c` ROWS; **Reading**: each boss fought in a sector takes that sector's weakness and keeps
its own resistances; the Main Deck's bosses keep their rows):

| Boss | Where | Weak before | Weak after | Resists (kept) |
|---|---|---|---|---|
| Arachnus | Main Deck room 38 | Sword | Sword (the Main Deck's) | none |
| Yakuza | Main Deck room 86 | Fire, Holy | Fire, Holy (the lead's words; the Main Deck's enemies are Sword) | Dark |
| The SA-X (and its monster) | Main Deck room 13 | Ice | Ice | none |
| The Omega Metroid | Main Deck room 63 | Ice | Ice | none |
| Charge Core-X | Sector 1 room 40 | neutral | neutral (the lead's "Core bosses are neutral") | none |
| Ridley | Sector 1 room 27 | Sword | Sword (Sector 1's) | Fire |
| Zazabi | Sector 2 room 18 | Fire (no row) | Fire | none |
| Nettori | Sector 2 room 22 | Fire | Fire (Sector 2's) | Ice |
| B.O.X. | Sector 3 room 23 | Thunder | **Ice** (Sector 3's) | none |
| Wide Core-X | Sector 3 room 25 | neutral | neutral | none |
| Serris | Sector 4 room 42 | Thunder (no row) | Thunder | Fire, Ice |
| Nightmare | Sector 5 room 20 | Holy, Thunder | **Fire** (Sector 5's) | Dark |
| Mega Core (the Varia Core-X) | Sector 6 room 13 | Holy (no row) | Holy | Dark |
| B.O.X. 2 | Sector 6 room 16 | Thunder | **Holy** (Sector 6's) | none |

The rest of each boss (its Core-X after it, its parts) is as before: the ability Core-X neutral; parts follow their
boss.

**Checks** (VERIFIED): `soma-elements-b` and `-c` (and their MARS-demo variants) now use weapons that show the new
weaknesses on the bosses' stand-in: B.O.X. Rahab's Sword ×2 (Vjaya ×1), Nightmare Laevatain ×2 (Mystletain ×1, Vjaya ×1,
Kaladbolg half), B.O.X. 2 Mystletain ×2 (Vjaya ×1). Mutation `bossown` (SOMA_EL_MUT_BOSS_OWN: the old rows) fails boss3,
boss5 and boss6 (each new weakness ×1, each old one ×2). The boss fights' own checks hit with the Broadsword (no
element), so they are unchanged.

### 13.3 Ridley's grab: never let go into a wall

**Cause** (VERIFIED, `tools/spikes/sx14/ridley_wall.py`, `soma-ridley-wall` with its mutation):

- Ridley's claw writes his place under it every frame it holds him (mf ridley.c RidleySamusGrabbed), wherever Ridley
  flies, up to about 230 sub-pixels either side of Ridley's middle (measured: his x 180-1034 while Ridley's 410-804).
- Room 27 (19 × 24 blocks) has walls in columns 0-1 and 17-18 and a ceiling five blocks deep. Near the right wall a
  one-block pillar (column 15, rows 5-9) closes a pocket behind it (column 16, rows 5-8), open air with no way in or out.
- Released inside the pillar (the claw can leave him there), the old code took him through it into the pocket
  (x 1048) and out of the room: he never landed, and ended in Sector 1 room 26. That is the lead's report.
- In four natural holds (1,200 frames, and three releases by Ridley's own scream after his charged swing, near each
  wall) the claw never put his body in a wall (Ridley flew lower), so the check puts him there on the release frame.

**Repair** (`soma.c`, before the re-seed takes up the place Fusion wrote; `boss.c` `boss_ridley_lives`). In Ridley's
room while Ridley lives, his body (12 × 28 px about his feet, soma.c's seven probes) is never left in solid tiles. A
place that puts it there is moved to the nearest clear one: 4 sub-pixels at a time up to 3 blocks, at each distance
first toward the room's middle across, then down, up, and away. Because it runs on every frame of the hold, the pillar
stops him at its side and he never reaches the pocket. Nothing changes elsewhere: outside Sector 1 one byte (the area)
is tested; in Sector 1's other rooms a scan of the 24 sprite slots finds no Ridley. No RAM, no patch site. **Reading:** "the position Samus would get" was not measured; this
is the "pushed out of solid tiles" answer.

**Check `soma-ridley-wall`** (VERIFIED; the playtest image with his pickups, Sector 1 room 27):
- Ridley comes and grabs him; his charged swing makes it scream and let go.
- On the release frame he is put inside the pillar (P), and later half into its left side (E).
- P: the frame after, he is at x 936, clear and on the room's side; he lands on the arena floor 64 frames later.
- E: likewise at 936, landing 82 frames later. Neither case had a frame in a wall.
- Mutation `ridleywall` (SOMA_MUT_RIDLEY_WALL) fails P: x 1048, the pocket, then room 26.

**The playtest pair** (`make sox-playtest-mode`, 11.1) rebuilt at 90a696c: image
aa8ad2cb5c4d1f31be7259f9ff897957c407a83d, the same .sav (8132ca3c98bbcf76181b6fa53fbb59441110e215); its Continue check
passes on it (VERIFIED). The mimic of 13.1 is in it.

### 13.4 Questions for the lead

1. The Mimic Soma: 14 of his swings of health and 3/4 of his strength (13.1)? Both are one line in numbers.h.
2. Yakuza is fought in the Main Deck, whose enemies are weak to Sword; it keeps Fire (and Holy), as you asked. Is that
   right? And should the fire effect be drawn on Yakuza (its room has no free graphics slot; drawing it would need OBJ
   tiles of its own)?
3. Should the bosses' resistances follow their sectors too (Nettori loses Ice, Ridley Fire, Nightmare gains Ice
   resistance in place of Dark, B.O.X. resists Fire, B.O.X. 2 Dark)? Built: their own kept.
4. The Core-X (Charge, Wide and the ability cores): stay neutral, as "Core bosses are neutral" said, or take their
   sectors' weaknesses too? And the SA-X and the Omega, Ice, or the Main Deck's Sword?

**Answered** (the lead, `00-lead-directives.md` on m1, ef45db9): "Good for now, I'll check. Yes, yes, yes, yes".
Batch 15 (14) builds them.

## 14. Batch 15: the lead's answers to 13.4 (m1 at ef45db9)

### 14.1 Bosses' resistances follow their sector too

The rule (`elements.c` ROWS, VERIFIED by the elements checks below): a boss fought in a sector is weak to, and resists,
what that sector's enemies are weak to and resist. Yakuza keeps the lead's Fire (and Holy) and, fought in the Main
Deck, resists what the Main Deck's enemies resist: nothing (**Reading**: the same rule, which the coordinator asked to
apply to every boss). The Core-X stay neutral; the SA-X and the Omega stay Ice.

| Boss | Where | Weak | Resists before | Resists after |
|---|---|---|---|---|
| Arachnus | Main Deck room 38 | Sword | none | none |
| Yakuza | Main Deck room 86 | Fire, Holy | Dark | **none** |
| The SA-X, its monster, its other sprites | Main Deck | Ice | none | none |
| The Omega Metroid | Main Deck room 63 | Ice | none | none |
| Charge Core-X and every other Core-X | (their rooms) | neutral | none | none |
| Ridley | Sector 1 room 27 | Sword | Fire | **none** |
| Zazabi (no row) | Sector 2 room 18 | Fire | none | none |
| Nettori | Sector 2 room 22 | Fire | Ice | **none** |
| B.O.X. | Sector 3 room 23 | Ice | none | **Fire** |
| Serris (no row) | Sector 4 room 42 | Thunder | Fire, Ice | Fire, Ice |
| Nightmare | Sector 5 room 20 | Fire | Dark | **Ice** |
| Mega Core (no row) | Sector 6 room 13 | Holy | Dark | Dark |
| B.O.X. 2 | Sector 6 room 16 | Holy | none | **Dark** |

**Checks** (the bosses' stand-in, `soma_elements.py` `BOSSES`). Each step holds a weapon of the element whose
resistance changed:
- Yakuza: Kaladbolg (Dark) ×1, was half.
- Ridley: Mandragora's blast (Flame) ×1, was half.
- Nettori: Rahab's Sword ×1, was half.
- B.O.X.: Laevatain half, was ×1.
- Nightmare: Kaladbolg ×1, was half; Rahab's Sword half, added.
- B.O.X. 2: Kaladbolg half, was ×1.

Mutation `bossres` (SOMA_EL_MUT_BOSS_RES_OWN: the sectors' weaknesses with the bosses' own resistances of before)
fails those steps; `bossown` (batch 14) still fails boss3, boss5 and boss6.

### 14.2 Yakuza's fire effect: the tiles and row it can have (measured; asked, not yet used)

The lead: its fire hit effect is to be drawn. Its room leaves no sprite graphics slot free (13.2), so the effect needs
OBJ tiles and a palette row of its own there. Measured (VERIFIED, `tools/spikes/sx14/yakuza_free.py`): the
soma-boss-yakuza session as it is, 5,615 frames in Main Deck room 86 (the grab, the slam, both phases, its Space Jump
Core-X broken and absorbed). It recorded every shown OAM entry's tiles and row, every frame, and OBJ VRAM and the
palette every 30 frames.

- **Palette rows** drawn with: 0-6, 8, 9, 11, 12, 14. Never drawn with: 7 and 13, neither ever written; 10 and 15,
  written but not drawn. Row 13 is sprite slot 5's row, which the next room's set loads again.
- **Tiles** no entry drew from, in two tile rows of 12 columns or more (an effect's shape, `elemfx.c`): all in the
  lower half (0x000-0x1FF), which the sprite slots do not hold. Tile rows 4-5 are Soma's red soul tiles (0x80-0x9C,
  0xA0-0xBC, m3-heroes.md 6), unused only because he threw none. **Tile rows 10-11, 0x140-0x17F**, all 32 columns:
  no entry drew from them in the whole fight.
- **But they are not empty:** 63 of the 64 hold Fusion's common sprites (`sCommonSpritesGfx`, mf `hud_data.c`, copied
  to OBJ tile 0x40 on by `HudGenericLoadCommonSpriteGfx` when the game is entered, not at a room load: a mark written
  there stayed through a door into room 44). Their source is in ROM, unpacked: tiles 0x140-0x17F are 0x083E619C on,
  both bases (VERIFIED: found byte for byte in the vanilla and MARS ROMs; tile row 11 is 0x400 bytes after row 10).
  So an effect drawn there must put those tiles back from ROM when it ends (no RAM needed).

**Granted** by the coordinating session (R2-ram.md): OBJ tiles 0x148-0x15F and 0x168-0x17F (columns 8-31 of tile rows
10-11, `elemfx.c`'s two places) and OBJ palette row 13, only in Main Deck room 86 while a Yakuza hit effect of his is
out, each tile restored from `sCommonSpritesGfx` when the effect ends or the room changes.

**Built** (`elemfx.c`, `symbols.txt`):
- When no slot is free, a hit whose owner is Yakuza (a part's through its primary) in Main Deck room 86 takes a place
  of its own, `G_YAKUZA` (struct Fx +0xA = 9, beside the slots 1-8). Its tiles are 0x140 + columns 8-19 (the first
  effect) or 20-31 (the second), rows 10-11, and its palette row is 13.
- Every way an effect ends goes through `fx_end`: its animation's end, the room changing, a canister, Shadow Knight or
  a companion taking the slot. For the Yakuza place it writes the effect's 24 tiles back from `sa_sCommonSpritesGfx`
  (0x083E419C, a line per base in `symbols.txt`; tile T at (T − 0x40) × 32).
- Row 13 is left as the effect wrote it: no sprite of the room uses it (measured), and the next room's set loads it.
- In every other room nothing changes: the place is asked only when no slot is free, and the room is tested then.

**Check `soma-yakuza-fx`** (VERIFIED; the playtest image with his pickups, Laevatain worn):
- Yardstick: before any hit, the 48 tiles equal Fusion's copy.
- A: the soma-boss-yakuza bot's charged swing into the open mouth. Its fire effect (n 2) was drawn in the Yakuza place
  from the granted tiles with row 13 for 40 frames. When it ended, every one of the 48 tiles was Fusion's copy again,
  byte for byte. Fusion's fire beam particle, spawned at him as `ParticleSet` makes it, then drew tile 0x16A from the
  first place, and every granted tile was still Fusion's copy.
- B: the next hit's effect, its tiles written (0x148), and a door into Main Deck room 44 while it was out. In room 44
  the effect was gone and every tile was Fusion's copy; the fire beam particle there drew them as Fusion's own.
- Mutation `fxkeep` (SOMA_MUT_YAKUZA_FX_NO_RESTORE) fails A and B: tiles 0x148, 0x149, 0x168 and 0x169 keep the effect's
  pixels. Mutation `fxnone` (SOMA_MUT_YAKUZA_FX_NONE) fails A: no effect in 4,000 frames.
- Looked at: `yakuza-fx-A-drawn.png` (the fire effect on Yakuza) and `yakuza-fx-A-splash.png` (the particle after). The
  particle's shown frame draws 0x16A, which the effect never wrote, so its picture is the same with or without the
  restore; the byte comparison of all 48 tiles is what tells them apart. (Its frame 0, tile 0x169, is never shown: a
  timer of 1 passes it, mf `ParticleUpdateAnimation`.)

## 15. Batch 16: the lead's playtest notes of 2026-11-27 (lane M; m1 at 43eaa87)

The lead, on release 344b (`00-lead-directives.md`, "playtest notes on release 344b"): "Mimic Soma stays frozen for
too long when hit with freeze by the player. It's easy to stunlock him. Make his freeze really short like it is for the
SA-X and prevent the cheese win"; "When the Mimic Core X steals Soma's souls, we hear the "good" sound effect of Soma
gaining a soul. Replace that with like a grunt or some negative sound"; "Have the SO-X Core-X give the player
Lightning Doll if they don't have it already, for consistency".

### 15.1 The freeze: measured; its length already the SA-X's; the cheese is a question

**Measured** (VERIFIED, `tools/spikes/mimic16/freeze.py`, outputs in `build/mimic16/`; the Soma mode's options on each
base). The SA-X boss frozen by Samus (New as SAMUS, the Operations Deck, the SA-X shown; her kit Missiles, Super and
Ice Missiles, every beam), 900 frames per way:

| Samus's attack | Vanilla base | MARS base |
|---|---|---|
| one Ice Missile, none while frozen | timer 240, frozen 80 frames (6 of 6) | the same (6 of 6) |
| an Ice Missile every 24 frames | renewed to 240 while frozen 34 times; never thawed | the same |
| one uncharged beam (Ice among the beams), none while frozen | 240, 81 frames (8 of 8) | no freeze |
| the uncharged beam, 2 frames in 8 | renewed 102 times; never thawed | no freeze |
| the charged beam, every 80 frames | renewed 22 times; never thawed | no freeze |
| health its freezing hits took | none, from any of them | none (the charged beam, which does not freeze it, took 30, 25, 15) |

The mirror frozen by Soma (the MARS base, New as SOMA, a new Soma's figures, its health 350), 1,800 frames:

| His attack | One freeze (no attack while it is frozen) | Attacking whenever near |
|---|---|---|
| Milican's Sword (`soma.c` swing_hit's petrify freeze) | 79 frames (12 of 12) | renewed 14 times, frozen from the first hit to its defeat (480 frames, 16 hits of 22 taken frozen); it began 1 attack |
| Catoblepas (`combat.c` ON_FREEZE), R held | 79 frames (17 of 17), frozen again 1 frame after each thaw; it began 0 attacks in 1,800 frames | renewed 45 times, frozen 1,426 frames to its defeat; 0 attacks |
| Cockatrice (`sc_stone_hits`), UP+B every 34 frames | 79 frames (11 of 11) | renewed 10 times, frozen 374 frames to its defeat; 1 attack |

Samus never meets the mirror: with Samus the hero the sprite is Fusion's SA-X (`mirror.c` `soma_sax_boss`, read), so
her freezes are the SA-X's above.

**What it shows.**
- **One freeze of the mirror already lasts the SA-X's.** Both start at 240 and thaw 3 a frame (`mirror.c` `ai_frame`,
  as mf `SaXUpdateFreezeTimer`): 80 updates. The mirror counts 79 because his hit sets the timer in the frame whose AI
  then thaws it; Samus's projectiles hit after the sprites' AI (INFERRED from the order; the 80 updates are the same).
  So the length is not changed. Check `mimic-freeze` pins it against the SA-X measured in the same session.
- **The stun-lock is the renewal.** Each of his three freezing attacks freezes and hurts it at once, and every hit
  renews the timer to 240, so attacking whenever near holds it frozen from the first hit to its defeat.
- **Vanilla gives no rule against it.** Fusion's SA-X is renewed while frozen and frozen again at once after a thaw:
  it has no time when it cannot be frozen. What vanilla has instead is that its freezing hits take no health (Ice
  Missiles on both bases, the Ice Beam on vanilla) and the hit that hurts it (MARS's charged beam) does not freeze it,
  so Samus must alternate two attacks. Soma's three do both in one. The rule is the lead's to choose (15.4).

**Check `mimic-freeze`** (MARS, about 25 s; VERIFIED): S, Samus: one Ice Missile at a time on the SA-X, 4 freezes, each
from 240, each 80 frames. M, the mirror: Catoblepas (7 freezes) and Milican's Sword (8 freezes), each 79 frames (the
SA-X's within its 1), never renewed (the bot does not attack it frozen), its place unchanged and no attack begun while
frozen. Mutation `thaw` (SOMA_MUT_MIRROR_THAW_SLOW: 1 a frame, Fusion's other sprites' rate) fails M: 239 frames.

### 15.2 The steal's sound: his hurt voice

- **Before** (read: `sox.c` `engine_step`): each soul reaching the core played 0xBC, the song Aria plays when a soul
  reaches its target (section 2), the soul-gained sound. The return at the Omega plays it too, where it is right.
- **Chosen: Soma's hurt voice, Aria's song 411**, the voice Aria plays one frame after an enemy's hit on him (measured
  in vanilla Aria, `m4-sound.md` 4; `sound.c` SONG_VOICE_HURT), the lead's own example ("a grunt").
- **Built** (`sox.c`): in the steal (the engine's mode 1) each arrival plays 411 in place of 0xBC, through the same
  path (`mirror_song`: Fusion's group 5, the header copy in `struct Mir` +0x1D0); the return keeps 0xBC. The 13
  arrivals come about 8 frames apart and each restarts the voice, as each restarted 0xBC. No new RAM or group.
- **Checks** (VERIFIED): `sox-steal` step `voice`: 13 songs started in the steal, every one 411; on an arrival frame
  group 5 plays the copy holding 411's track. Mutation `stealsong` (SOX_MUT_STEAL_SONG_OLD) fails it (13 times 188,
  0xBC). `sox-omega` step `return`: its 13 songs are 0xBC.
- **Not done:** nobody listened to it.

### 15.3 The SO-X's Core-X gives Lightning Doll

- **What it gave before** (read: `mirror.c` pose 0x4B, `sox.c` `sox_return_step`; seen in `sox-omega`): his red, blue
  and yellow souls back (the lock's bit cleared, the record committed), Fusion's energy full (42 of
  `SpriteUtilHealSamusOfOneTank`), the event 0x6B (the Omega vulnerable) and the music faded; then `soma.c`
  `omega_frame` gives back his HP and MP. No soul of its own. Nothing of Samus's: Fusion's X, whose absorption gives
  her its upgrade (on MARS the Omega Suit, MARS's `EventUpgradeInfo` entry 18, read), never comes with Soma.
- **Built** (`sox.c` `give_doll`): at the return's end, before the lock is lifted, if his record owns no Lightning Doll
  (red soul byte 45: nibble 44 of both groups, player block +0xC0 and +0xDC), one is added as Aria's own pickup adds a
  soul (the first group's nibble up by one; `pickups.c` `give`). `lock_set` then commits the record. Nothing is shown
  (no box or banner). `struct Sox` +0x2B (a pad before) counts it. With Samus the hero nothing changes.
- **Checks** (VERIFIED): `sox-omega` step `doll`: owning none as the SO-X comes, after the return one (counted 1);
  mutation `nodoll` (SOX_MUT_NO_DOLL) fails it. `sox-omega-souls`: owning two, after the return still two, none given;
  mutation `dollalways` (SOX_MUT_DOLL_ALWAYS) fails it (three).
- **The logic is unchanged.** VERIFIED (`world.load_world()`, the finale's 76 edges in `after_ponr`): no edge from the
  Omega on (the ship, the room before Julius, Julius, the Chaotic Realm, Chaos) names Lightning Doll (`aria.52d`), and
  the goal edges give nothing. So the logic counts nothing this Core-X gives, and a Lightning Doll given there opens
  nothing it walks.
- **Lane K's heal** at the same moment lives in `mirror.c` pose 0x4B; this lane changed only `sox.c` there.

### 15.4 Question for the lead: the rule against the stun-lock

Vanilla has no time after a thaw when the SA-X cannot be frozen; its freezing attacks simply take no health. Two ways:

- **A (recommended): a freeze, once begun, cannot be begun again or renewed for 200 frames** (the SA-X's 80 frozen,
  then 120 frames, 2 s, free). His freezing attacks still hurt the mirror in that time, as his other attacks do. One
  counter, one line in `numbers.h`. Catoblepas, Milican's Sword and Cockatrice then freeze it at most 80 frames in
  every 200, and it can attack in between.
- **B (vanilla's own model): his freezing attacks freeze the mirror and take no health from it**, as Samus's Ice
  Missiles freeze the SA-X. This does not stop the stun-lock: Catoblepas renews the freeze while he swings another
  weapon, as Samus can alternate her missiles and her charged beam. Milican's Sword would hurt it no more.

RAM for A: one byte, `struct Mh` +0xF (IWRAM 0x03006C4F, its last padding byte, cleared by Fusion's start-up), to be
granted.

**Answered** (the lead, through the coordinating session): "A: 200-frame lockout"; `struct Mh` +0xF granted
(R2-ram.md). Built in 15.6.

### 15.5 Resources and images (as first built; 15.6 has the lockout's)

- No new RAM, patch site, OBJ tile, palette row or track group: the steal's voice uses the mirror's song path, the
  doll's count a pad byte of `struct Sox` (+0x2B), both inside lane SX's grants (`m3-heroes.md` 6 updated).
- The Soma hero unit changed (`sox.c`; `mirror.c` only a test define), so every image with the hero units changed.
  Built in this worktree (VERIFIED): `make samus-mode` 52bd4d86bf193237020ff65d6a51f0eac1568d99, `make demo`
  d188c30f7469f9b640c215e3a8d5578d21d5bd0e, `make demo-mars` 9e732cf884376b8d081f5afada38e46388afdbca (batch 15's at
  403fae6: f803642b, 7c6f724a, 0ab643ee, `m14-integration.md` 19.3). `make rando` was not run here.

### 15.6 The lockout (the lead's answer A)

- **The rule** (`numbers.h` MIMIC_FREEZE_LOCK 200): on the first frame of a freeze on the mirror, `mirror.c`
  `ai_frame` sets `struct Mh` +0xF to 200 and counts it down every frame. While it runs, `mirror_freeze_ok` answers 0
  for the mirror's slot, and his two freeze paths treat the hit as not freezing: `combat.c` `attack_box` (Catoblepas,
  Cockatrice) and `soma.c` `swing_hit` (Milican's Sword), one marked block each. So no freeze begins or is renewed
  for 200 frames from a freeze's start (the first can come 201 frames after), and the hit hurts the mirror unfrozen
  as his other attacks do (a hit that would kill it now kills it: the "1 health, frozen" rule is a freeze's).
  Fusion's SA-X (Samus the hero) is not touched: `struct Mh` +1 is 0 then.
- **Check `mimic-freeze`, extended** (VERIFIED; the bot now attacks whenever near, frozen or not, the stun-lock's way;
  it presses A when the mirror's own Catoblepas has petrified him):

| | Freezes | Each lasted | Renewed | From a freeze's start to the next | Hits on it unfrozen in a lockout | Its attacks begun |
|---|---|---|---|---|---|---|
| Samus's Ice Missile on the SA-X (the yardstick) | 5 | 80 | 0 | (her bot waits for each thaw) | | |
| Catoblepas, 1,000 frames | 4 | 79, 79, 79 | 0 | 217, 217, 211 | 11 | 2 |
| Milican's Sword, 1,000 frames | 4 | 79 (4 times) | 0 | 224, 224, 224 | 15 | 6 |
| the same, mutation `lock` (SOMA_MUT_MIRROR_NO_FREEZE_LOCK: as before) | 22 and 32 | never thawed | 21 and 31 | | 0 | 0 and 1 |

  Mutation `lock` fails it; mutation `thaw` still fails it (15.7).
- **Seen in the spike too** (`freeze.py mirror milican`, the old bot, VERIFIED): 4 freezes of 79 frames, never
  renewed; the mirror began 10 attacks and lasted 966 frames, where before it began 1 and fell at 694.
- **Resources:** `struct Mh` +0xF (granted); shared files `combat.c` and `soma.c`, one marked block each. No site,
  tile, row or group.

### 15.7 Checks run and images (the lockout's build)

VERIFIED on this build: `make test-unit` 492 tests OK (one expected failure); the 26 sax, sox and mimic checks
(`goal-mimic`, `mimic-freeze`, the 17 `soma-sax*`, the 8 `sox-*`) PASS, JOBS=4; mutations `lock` and `thaw` fail
`mimic-freeze` as above (with the lockout, `thaw`'s 239-frame freezes outlast it and are renewed: never thawed).
Images: `make samus-mode` 6001e6b9c118e7afe50aba3faf97df666cfba05d, `make demo`
6dcc8107c47c9d29403c6e2c6687a4ca9744c1a4, `make demo-mars` 4d11cfb0b1ad9fc244543f6d17e7946d1588a68b (they replace
15.5's). `make rando` and the full suite were not run here.

### 15.8 Two notes on batch 16's endgame save: the whole groan; turning while held

The lead, on the endgame save: "Soma's groan during the soul-steal is better, but can you make it so the full groan
plays at the end of the soul steal? It kinda stutters currently"; "Can you make it so Soma can change the direction
he's facing from crouched right to crouched left - during the SO-X cutscene when he's immobilized. in the Samus
equivalent, she can look up and down, so this would be similar."

- **The groan once, whole** (`sox.c`): the steal's 13 arrivals play nothing (they restarted 411 about 8 frames apart:
  the stutter); when the steal ends (the engine done, just before the core's flee) `sox_core_x` plays 411 once on the
  same path. The return at the Omega keeps 0xBC at each arrival. `sox-steal` step `voice` (VERIFIED): no start while
  the souls arrive; one start, 411, on the frame the steal ends (13 arrived); group 5 plays its copy for 14 frames
  until it stops by itself, with no other start. Mutation `voiceeach` (SOX_MUT_STEAL_VOICE_EACH, the 15.2 build)
  fails it: 13 starts of 411 during the arrivals.
- **Turning while held** (`soma.c` `omega_frame`, lane B's hold): while the Omega's hold keeps him (Fusion's pose lock
  0x80: from the swipe until the SO-X's return clears it, and in the fight's later holds), LEFT or RIGHT alone sets his
  facing (gSamusData.direction) that way. Nothing else of the hold changes: the same pose 0x3F, no speed, no step; his
  crouch is drawn mirrored by `soma_gfx.c` from the facing. The SO-X's scene does not read his facing (its souls fly to
  his place). `sox-omega` step `turn` (VERIFIED): 20 and 70 frames after the SO-X comes, LEFT then RIGHT held 4 frames:
  direction 0x10 to 0x20 and back, x 1122 and y 703 unchanged, pose 0x3F, the lock 0x80 kept, his two body entries
  mirrored (both, then neither); every other step of `sox-omega` passes as before. Mutation `noturn`
  (SOMA_MUT_OMEGA_NO_TURN) fails it.
- **Resources:** none new. Shared file `soma.c`: `omega_frame` takes the held keys too (one marked block).
- **Run on this build** (VERIFIED): see 15.9.

### 15.9 Checks run and images (15.8's build)

On the integration branch's 3e4309e plus this change, VERIFIED: `make test-unit` 503 tests OK (one expected failure);
the 26 sax, sox and mimic checks PASS, JOBS=4; mutations `voiceeach` and `noturn` fail their steps alone. Images:
`make samus-mode` c51c4567f5fe3aee6a43a9b47d6647b2495c710f, `make demo` f56435a83e30fc63cbf295c9c8f8397193508c30,
`make demo-mars` 571013e72858851bf1848bd32e8066b2e4b1e277. `make rando` and the full suite were not run here.

## 16. Batch 17: the stuttering grunt back, the whole one kept (lane M; m1 at c5a34f8)

The lead: "I liked the stuttering grunt during the soul steal, just leave the full grunt at the end".

- **Built** (`sox.c`): each of the steal's 13 arrivals plays 411 again (15.2's stutter), and when the steal ends
  `sox_core_x` plays 411 once more (15.8). The 13th arrival's voice has ended by then (the bursts run about 16
  frames after the last arrival), so the last one plays whole. The return keeps 0xBC.
- **Check `sox-steal` step `voice`** (VERIFIED): 13 starts while the souls arrive, every one 411; one more on the
  frame the steal ends; it plays 14 frames and stops by itself, with no other start. Mutations `noarrival`
  (SOX_MUT_STEAL_NO_ARRIVAL_VOICE, c0cd183's silent arrivals: 0 arrival starts) and `noend`
  (SOX_MUT_STEAL_NO_END_GROAN, 7042e3f's: no start at the end) each fail it; `voiceeach` is gone (it was `noend`).
- **Run on this build** (VERIFIED): `make test-unit` 503 tests OK (one expected failure); the sox and mimic checks
  (`goal-mimic`, `mimic-freeze`, `soma-sax-mimic`, the 8 `sox-*`) 11 of 11 PASS, JOBS=4. Images: `make samus-mode`
  51023ae09d5bb580d5fbd50b769a0be044b041e3, `make demo` 8eb325df58a44f8d2f5b3736aa5f713673e0246f, `make demo-mars`
  31cf42178ca716148b5b51c020e6abf578cf80ee.
