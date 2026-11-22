# M14 SX: the SO-X ending (round R2, lane SX)

The lead's "larger idea" of 2026-11-21 (`00-lead-directives.md`, "the generator's eight questions; playtest notes; the
SO-X ending"), planned in `m14-randomizer.md` 8. Its base is round 5's Soma in the SA-X's place (`m12-sax-soma.md`,
`src/soma/mirror.c`; here "the SO-X", the lead's name for it).

**State (2026-11-22):** measured and designed. Nothing is built yet: the design needs two patch sites, an EWRAM
range, one bit of Soma's record and OBJ tiles and rows that are not granted (section 6). Spikes:
`tools/spikes/sox/chaos.py`, `mimic_end.py`, `omega.py`; their outputs are in `build/sox/`.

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
- **Its resting place is stale.** Room 13's go-mode set (spriteset 84) holds the SA-X boss alone, so no target sprite
  sets the resting place there (mf `target.c` `TargetCoreX`, read). The core flies to whatever place the last room
  with a target left in IWRAM. Fusion's start-up clears it, so after a Continue it is (0, 0).
  - INFERRED from the read and the run: the value measured came from an earlier room of the check's route.
  - **Without a jump high enough the hero never reaches it.** A new Soma's jump under it, from the floor, rose to
    y 1661, short of the 1083 needed, in 1,000 frames of tries. MARS's hatches stay locked until the flee's end, so he
    is shut in. This holds today, before any SX change. It is a gap in the current build (section 5.1 proposes a fix).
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

## 5. The design

### 5.1 The steal (room 13, Soma the hero)

- **The core's resting place, for Soma:** when the Ice Beam Core-X takes pose 0x5C with Soma as the hero, its resting
  place is set to the arena's middle, 2 blocks above his feet (x 1100, y 1855 - 128 in sub-pixels). He reaches it by
  walking under it, so any Soma can "attempt to collect it". **Reading**, to confirm. Samus keeps Fusion's (stale)
  place, as MARS has it.
- **The trigger is Fusion's own:** the core in pose 0x37 and the hero within its 3-block box. With Soma as the hero
  the core takes a pose of the steal's (0x39: `BeamCoreX` has no case for it, so Fusion leaves it alone) instead of
  0x38. It is drawn steadily and stays where it is.
- **The stun:** his ground flinch (Aria's, as a hit, with no HP lost). Then he is held standing, facing the core: no
  keys act, and Fusion's `gPreventMovementTimer` is kept up, as his pickup box does. This is as Aria holds him through
  Chaos's intro.
- **The souls:**
  - 13, one every 8 frames, from his middle (16 px above his feet).
  - Colours red, blue, yellow in turn, as Chaos's.
  - Each flies on Aria's rule of section 2, with the core as its target (heading at it, turned -0x1000 plus up to
    0x1FFF).
  - Sparkles every second frame.
  - At the core: Aria's burst (animation 12) at the core, and song 0xBC.
  - Drawn from Aria's data in the image at run time: the sheet's cells are copied to OBJ 0x380-0x3FF and Aria's rows
    6-9 are packed into Fusion rows 15 and 14, as lane P's canister souls are (`m8-soma-pickups.md` 16.3), in this
    lane's own code.
- **Then:** his souls are taken (5.2). The core takes Fusion's pose 0x38 with its 180 frames and flees as Fusion's.
  MARS's flag and the door unlock follow at its end. He is free once the last soul is in.

### 5.2 No soul use until the Omega (the lock)

- **Where it is kept:** a bit in Soma's own record, the status byte +8 (payload +0x198), bit 1, "his souls taken".
  It is set at the steal and cleared at the return (5.4).
  - Bit 0 of that byte is the charged swing (`m13-charged-swing.md` 6). The castle keeps the whole byte across its
    boots (`src/aria/doppel.c` `struct Dg` +0xF), so the bit follows him through a crossing, a save and a Continue.
  - A death goes back to the last commit, as everything else does.
- **On the station:** `combat.c` `sc_resolve` (one marked block) treats his red, blue and yellow souls as none while
  the bit is set. His record keeps what he wears, so the souls come back as they were. An active blue soul is ended
  as at 0 MP.
  - His ability souls stay: the back-dash, slide, double jump, kick, Hippogryph and water souls. Chaos takes only the
    three colours (section 2). **Reading**, to confirm (question 1).
  - The pause menu still shows what he wears. Re-equipping does nothing until the return.
- **In the castle:** see question 2 (recommended: Aria's own Chaos rule, his MP held at 0 while the bit is set,
  through the Aria unit's existing HUD hook; no new site).

### 5.3 The SO-X at the Omega (room 63, Soma the hero)

- Fusion's sequence is kept up to the SA-X's forming: the X enters, floats, and turns into it with the mosaic. In this
  story it is the core that fled with his souls.
- From the SA-X sprite's first frame (0xC9, pose 0x59), a word in Fusion's primary AI table sends it to this lane's
  code while Soma is the hero:
  - Fusion's `SaXOmega` runs every frame for the poses, so its run, its stops, its shots' timing and the Omega's
    reactions stay Fusion's.
  - The picture is the mirror's (`mirror.c`): his body's frames recoloured red, in OBJ 0x200-0x23F with row 8.
    `gSaXData.screenFlag` is kept 0, so the SA-X's own picture is not drawn.
  - The animations follow the poses: Aria's fall, landing, stand and run, the soul throw at each shot, and the hurt
    (knockback) when swiped.
- **Lightning Doll instead of the Ice Beam:**
  - On each frame Fusion would shoot (poses 0x43 and 0x46's shots), the `SSPRITE_SA_X_ICE_BEAM` it made is taken away
    at once.
  - `reds.c`'s Lightning Doll (kind `K_DOLL`) is thrown through lane O's owner record, as the mirror throws its red
    souls: tiles from 0x240 (0x240-0x25C and 0x260-0x27C), row 9, OAM matrices from 17. The doll is flipped, never
    turned.
  - It follows Aria's numbers (`m8-soma-souls.md` 14.10): 16 px before it and 28 px up, songs 0x1A9 and 0xE9, its
    growing box.
  - Its hit function hurts nothing: the Omega is immune until 0x6B, as against the SA-X's beam.
- **Swiped:** pose 0x47 is Fusion's (the Omega sets it), drawn as his air knockback picture while it is thrown back.

### 5.4 The burst and the return

- At pose 0x49 (where Fusion reverts the SA-X to an X), the SO-X instead:
  - advances the event to 0x6A, as Fusion's 0x49 does;
  - holds the sprite in a pose of its own, undrawn;
  - shows Aria's burst at its middle;
  - lets 13 souls leave it, one every 8 frames, colours in turn.
- Each soul flies on Aria's rule with him as the target: it leaves heading away (+0x3000 plus up to 0x3FFF), then turns
  into him, as a soul from an enemy does. At him: the burst and song 0xBC.
- Drawn in OBJ 0x200-0x27F with rows 8 and 9: the SO-X's own, free once it has burst.
- When the last soul is in, what Fusion's X does when it is absorbed:
  - `gPoseLock` to 0, which frees him (`soma.c` `omega_frame` stands him up);
  - the event to 0x6B (`EventCheckAdvance`), with the music faded as the X fades it;
  - the sprite goes.
- Then the bit is cleared and his souls are back (`sc_resolve`). `omega_frame` gives his HP and MP back, as today. The
  Omega's own `OmegaMetroidKilledSaX` makes it vulnerable and plays its music.
- No X is left to jump into (the `soma-boss-omega` checks' absorb step changes, section 7).

### 5.5 With Samus as the hero

- Everything is Fusion's (and MARS's): the SA-X's fight, the core's flee and the Omega's SA-X. The two table words
  call Fusion's own routines first.
- If Soma's bit is set when the Omega's X is absorbed (event 0x6B) with Samus as the hero, the bit is cleared in his
  stored record (`kernel_hero_read`/`write`). His souls come back whoever finishes the Omega. **Reading** (question 6).

### 5.6 Code

- A new file `src/soma/sox.c` (this lane's): the steal, the lock, the SO-X's acts at the Omega, and a small soul-flight
  engine.
  - The engine holds up to 13 souls, their sparkles and bursts, Aria's homing rule, and its cells and colours from
    Aria's data at run time.
  - It is separate from lane D's `pickups.c` `struct Cb`, which is compiled only with `SOMA_PICKUPS` and tied to
    canisters. Lane D could later share it.
- `mirror.c` (this lane's) draws the SO-X's body and calls `sox.c` from its existing `mirror_draw` and
  `mirror_transfer`. So `soma_gfx.c` gains no new hook.
- `struct Mh` +0xE (its padding) holds the act: 0 none, 1 the steal, 2 the SO-X, 3 the burst.

## 6. Resources: the request

Nothing below is granted yet. Each item has a fallback where one exists.

| What | Where | Why | Checked |
|---|---|---|---|
| Fusion patch site, word, every base, `define AOF_HERO_UNITS` | 0x0879A5A4: PrimarySpriteAiPtrs[0xC2], the Ice Beam Core-X; word 0x0802EAA1, guard len 4 sha1 671daf4e097b0a81e21dcd2f69b97c454421afe8 on vanilla, mars and mars-demo | the steal; Soma's resting place | VERIFIED: `patchspec.py guard` on the three bases; no `patches.json` on m1 names it |
| Fusion patch site, word, every base, `define AOF_HERO_UNITS` | 0x0879A5C0: PrimarySpriteAiPtrs[0xC9], the SA-X (omega); word 0x0801B9A1, guard sha1 899d8d74460438e968ad91975e0d90623b7e6414 on the three bases | the SO-X at the Omega, the burst, the return | as above |
| Fusion EWRAM | 0x02019E00-0x02019FFF (512 B, just after `struct Mir`; left free so far, the `soma-sax` checks' canary) | `struct Sox`: the act's state, 13 soul records, sparkles, bursts, the cells' table | Inside the range `port-ram-watch.md` measured free; nothing in `src/` names it (grep). The canary step stays valid: `struct Sox` is untouched until the steal begins, after the checks read it. **Fallback:** `struct Mir` itself (the mirror's 0x200 bytes are idle once its monster comes and at the Omega), at the cost of one struct meaning two things |
| Soma's record | status byte +8 (record +0x1A8, payload +0x198), **bit 1**: his souls taken by the core X | the lock across saves, deaths and crossings | bit 0 is the charged swing (`charge.c`, the only writer: `|= 1`); bits 1-7 unused (VERIFIED, grep of `src/`); the castle keeps the whole byte (`doppel.c` `D.st8`, read at boot, written back at every store) |
| OBJ tiles and rows, room 13 (Main Deck 13), from the monster's death to the core's flee | tiles 0x380-0x3FF (sprite slots 6 and 7), rows 14 and 15 | the steal's souls, sparkles and bursts | measured unused then (section 3); the monster's use ends with it |
| OBJ tiles and rows, room 63 (the Omega), while the SA-X sprite lives with Soma as the hero | tiles 0x200-0x27F, rows 8 and 9 (the SA-X's own) | the SO-X's body (0x200-0x23F, row 8), its Lightning Doll (0x240-0x27C, row 9); after the burst, the souls | measured: only the SA-X and Fusion's X use them (section 4); with Soma there is no X after the burst |
| Shared file | `src/soma/combat.c` `sc_resolve`: one marked block | the lock on the station | lane O's file: one line-group, marked "Lane SX" |
| IWRAM | none new: `struct Mh` +0xE (its padding, this lane's) | the act | |
| OAM matrices | none new: the owner record names 17-22 as the mirror's does; the doll never turns | | |
| Seed region, save chip rows | none | | |

If the castle lock is wanted (question 2): one call from the Aria unit's existing HUD hook (`src/aria/doppel.s`, the
call `aria_landing_frame` sits beside), reading `struct Dg` +0xF bit 1 and holding Aria's MP (0x0201327C) at 0. That
needs no new RAM or site, but it is a line in lane GA's area of `src/aria/`.

## 7. Checks planned, each with a mutation

| Check | Steps | Mutation |
|---|---|---|
| `sox-steal` (MARS, Soma) | the core rests at the Reading's place; he walks under it; the stun (no key acts while held); 13 souls from his middle, each flight's speed and turn step frame by frame as Aria's rule, OAM entries in 0x380-0x3FF with rows 14-15; 13 bursts at the core and song 0xBC each; then pose 0x38, the flee, MARS's story flag 8 and the doors | `SOX_MUT_NO_STEAL` (Fusion's flee at once) fails at the stun |
| `sox-lock` (MARS, Soma) | after the steal: UP+B throws nothing, his blue soul does not come out, his yellow soul's figure is not in his figures (struct Bal), his double jump still works; the bit set in his record; a station save, a death and Continue: still locked | `SOX_MUT_NO_LOCK` fails at the throw |
| `sox-omega` (MARS, Soma) | the SO-X drawn (entries in 0x200-0x23F, row 8, red), screenFlag 0; no `SSPRITE_SA_X_ICE_BEAM` alive; reds.c's doll thrown (a slot of `K_DOLL`, entries from 0x240, row 9); the Omega screams and swipes (0x47); the burst: 13 souls into him; event 0x6B, the lock 0, the Omega's immunity gone, his HP and MP back, the bit clear, his red soul throws again | `SOX_MUT_OMEGA_OLD` (Fusion's SA-X and X) fails at the drawing; `SOX_MUT_NO_RETURN` (no souls given back) fails at the end |
| Samus's yardstick (a step of `sox-omega`) | New as SAMUS: Fusion's SA-X, its X and her Ice Beam, frame for frame as before the words (the same frames as section 4's run with her) | covered by the words' pass-through |

Existing checks that change:
- `soma-boss-omega` and `soma-boss-omega-vanilla`: the SA-X becomes the SO-X with Soma, and their `absorb` step (a
  double jump into the X) becomes the souls' return.
- `soma-sax-omega` (`m12-sax-soma.md` 16.7, Fusion's SA-X picture with Soma at the Omega): superseded. It becomes the
  SO-X's picture step.

This lane updates all three.

## 8. What it means for the logic (for lanes L and G)

- After the steal, Soma has no red, blue or yellow soul until the Omega's burst. The way from the Operations Deck
  through the destruct sequence (the Operations Room) to the Omega must not need one when Soma is the hero. That
  rules out the Giant Bat's flight and Black Panther, for example.
- His ability souls stay (if question 1 is answered as recommended).
- With 5.1's resting place, reaching the core needs nothing more than walking. Without it (Fusion's stale place), the
  core can be out of a plain Soma's reach, and the room's hatches stay locked until it flees (section 3).

## 9. Not done

- Everything in section 5 (the build), waiting for section 6's grants.
- The castle lock, waiting for question 2.
- Frame time in room 63 with the SO-X and its doll: to be measured (the mirror costs 1-4 scanlines in room 13,
  `m12-sax-soma.md` 3.2).
- Whether Fusion's stale resting place is also a problem for Samus on MARS, in a real route: not measured (section 3
  measured it after the check's warp route only).
- Effort: about 1 to 1.5 aw for section 5 with its checks (ASSUMED).

## 10. Questions for the lead (each with a recommendation)

1. **"No soul use":** do his ability souls (back-dash, slide, double jump, kick, Hippogryph, water) stay?
   *Recommended: yes.* Chaos's intro takes only the red, blue and yellow souls, and the way to the Omega stays
   walkable.
2. **In the castle** (he can still cross there between the mimic and the destruct sequence): locked there too?
   *Recommended: yes, by Aria's own Chaos rule.* His MP is held at 0, so his red and blue souls cannot be used and the
   bar shows it. His yellow soul stays in the castle.
3. **The stun:** his flinch and then held standing for the steal (about 2 s), with no HP lost?
   *Recommended: yes, no damage*, as Aria holds him through Chaos's intro.
4. **The core's resting place** for Soma: the arena's middle, low enough to walk under (Fusion's is left over from the
   last room with a target, and can be out of reach and lock him in)?
   *Recommended: yes.* Samus keeps Fusion's.
5. **The SO-X at the Omega whenever Soma is the hero**, even if Samus fought the mimic and his souls were never taken?
   *Recommended: yes.* The same picture either way.
6. **If Samus finishes the Omega** while Soma's souls are taken: do they come back then?
   *Recommended: yes.* The bit is cleared when the Omega's X is absorbed, whoever the hero.
7. **How many souls** fly each way?
   *Recommended: 13, red, blue and yellow in turn*, as Chaos's intro. Not one per soul he owns: 120 souls would take
   16 s.
