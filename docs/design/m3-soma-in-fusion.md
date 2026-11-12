# M3 Soma in Fusion: Soma as the visitor hero on the station (stage 2 of "either hero in either world")

> **Superseded in part by stage 4 (2026-11-11).** His swing, red soul and MP, his hurt, death, damage and refills,
> Samus's kit while he plays, and his sounds are now as `m4-soma-combat.md`, `m4-soma-life.md` and `m4-sound.md`
> describe; the unit has fourteen guarded patches and its IWRAM reaches 0x0300636F. Sections 4 and 5 below describe
> the unit before that. The map of what the unit uses today is `m3-heroes.md` section 6.

The Soma unit (`src/soma`) is now a shipping unit: when the kernel says Soma is the active hero, he is the player in
Fusion from the first lit frame of every arrival, Continue and restore, on all three Fusion bases (vanilla, mars,
mars-demo). His HP and MP come from his record in the kernel's shared block and go back into it at every exit and
every station save; a death restores the checkpoint's Soma. When the active hero is Samus, an image with the unit
plays exactly like one without it (compared byte for byte, section 6).

Everything here ran in mGBA 0.10.5 with its HLE BIOS (through `tools/sram_trace.py`); nothing ran on hardware. Fusion
addresses are vanilla unless marked MARS address.

Read with: `m3-hero-kernel.md` (the kernel contract, its section 7), `port-soma-all.md` (the test unit this copies),
`port-hero-records.md` (the record format), `port-soma-hud-menu.md` 3 (the numbers).

## 1. Results in one page

- Soma arrives in Fusion as the visitor: fresh (no record: HP 320, MP 120) and with a record (HP and MP from it), and
  the switch is already set at the first lit frame. VERIFIED (`soma-visitor` steps B, C, on vanilla, mars, mars-demo).
- A station save as Soma commits his record (HP as he had it, every other payload byte as Aria wrote it, a correct
  CRC-16) with Soma active; Samus's record stays invalid; Fusion's committed slot holds Samus's own `gEquipment`
  exactly as at the arrival. VERIFIED (step D, with Fusion's real save-pad sequence).
- A death as Soma runs Fusion's death (game mode 8), the kernel's restore and Continue: Soma again, with the
  checkpoint's HP (111), not the later live record's (55). VERIFIED (step E, screenshots looked at).
- The real exit (`fusion_leave`, LEFT into the Sector 1 tube) writes his record into the live block before the hand-over;
  re-entering through a different boundary end (s1-s2-tube-s1, room 48) he reads back the whole record byte for byte,
  and Samus's `gEquipment` is untouched in Fusion's live slot and in RAM. VERIFIED (steps F, G).
- The save-chip trace is clean: 118,030 stores in each session, 0 violations. VERIFIED (step H, three bases).
- With Samus as the hero, an image with the hero units equals one without: screens at 12 points, EWRAM, VRAM, palette,
  OAM, IWRAM outside the unit's range (apart from stack and return-address residue, section 6) and the whole save chip
  after a crossing. VERIFIED (`soma-native`, vanilla and mars).
- With the new Fusion hook every emulator check passes: 68 of 68 in a private copy of the tree with a stub Samus unit,
  then **75 of 75 in the real tree** at 15:46 (with the other stage's Samus unit and checks as they were then;
  `python3 tools/test_emu.py --out build/soma-ship/real-all --jobs 6`). 164 unit tests pass; `tools/patchspec.py
  check` passes for all nine Soma patches on all three bases. VERIFIED (section 8).
- Not done: Samus's own record (the native side of the contract in Fusion), the fresh visitor's record at an exit,
  menu, sounds, pickups for Soma; see section 4.

## 2. What the shipping unit is

`src/soma` (region `soma_unit` 0x09810000, 8,172 bytes as built), built in only with `build_combined.py --hero-units`:

| File | What |
|---|---|
| `soma.c`, `soma_gfx.c`, `hud.c`, `orig.s` | copied from the test unit `soma-all` (left as it was); movement, weapons, drawing, HUD |
| `hero.c` (new) | who the hero is (`soma_resolve`) and his record (`soma_hero_store`) |
| `numbers.h` (new) | every number of decision H4, named |
| `symbols.txt`, `patches.json` | the test unit's, renamed `soma-*`; the same nine guarded patches on every base (MARS guard on HudDraw, per-base `sa_HudDrawEnergy`) |

Changes against the test unit:

1. **The switch comes from the kernel.** `soma_resolve()` runs once per Fusion start-up: every arrival, Continue and the
   restore after a death is a start-up, and Fusion's start-up clears IWRAM, which clears the resolve marker. It is
   called from the first `SamusUpdateGraphics` (room load) or `SamusUpdate`, both main-loop code in System mode, never
   from the VBlank handler (`TransferSamusGraphics` runs there and does not call it). It asks
   `kernel_hero_active()`; if Soma, it reads his record (`kernel_hero_read`, then checks hero id, version, size and
   CRC-16 itself), sets HP and MP from it, grants his moves, publishes the store routine and sets the switch. If Samus,
   it only records that it ran.
2. **The HUD mailbox moved** from 0x03007FE0 (the BIOS-reserved area above the SVC stack, an open defect of the test
   unit, and the hero-probe's mailbox) to 0x03006130, inside the unit's own IWRAM, cleared with it.
3. **H4's damage-in rule** applied (section 5).
4. **Moves:** back-dash and slide granted to the visitor (`SOMA_VISITOR_ABILITIES`). Without the slide, an arrival in a
   one-block passage was a soft lock (he arrives crouched and cannot walk crouched; measured).

RAM (IWRAM, all inside the range the test unit already used; ASSUMED free on vanilla and MARS on the test unit's
evidence): 0x03006000-0x0300603F SomaState, 0x03006040 weapon state, 0x03006070 drawing state, 0x03006080-0x0300611F
Fusion's saved HUD label tiles, **0x03006120-0x0300612F `SomaHero`** (resolved, hero, record valid, stores, the store
routine's address at +4, max HP/MP, HP/MP at the arrival), **0x03006130-0x03006137 the HUD mailbox**. The record buffer
is EWRAM 0x0203E800 (the hero-rec buffer), used only inside one call.

## 3. The hooks, their sites and reasons

| Site | Where | Why |
|---|---|---|
| Samus's function-pointer table 0x0828FD00/04/08/0C/10/18 (words) and longjumps at SamusDraw 0x0800C594, TransferSamusGraphics 0x0800DF94, HudDraw 0x08072768 | `src/soma/patches.json` | unchanged from `soma-all` (`port-soma-all.md` 1-2); same words on MARS; HudDraw has a MARS guard |
| first `SamusUpdateGraphics` / `SamusUpdate` of a start-up | `soma_update_graphics`, `soma_update` call `soma_resolve` | contract rule 1 (arrival): the first main-loop code after the engine's own slot load that runs before any frame is lit |
| `fusion_leave`, after the live slot is written and checked, before `kernel_save_mark_live` | `src/fusion/crossing.c` `visitor_store()` | contract rule 2 (exit) |
| `fusion_quicksave` stage 2, before `kernel_save_commit_begin` | `visitor_store()` | contract rule 3 (save point) |
| death | none | contract rule 4: Fusion's death reaches game mode 8, the kernel's restore runs; the next start-up re-reads the checkpoint's block |

**The link between the two units is one IWRAM word**, 0x03006124. The build links each unit against the kernel only,
so `src/fusion` cannot name `soma_hero_store`; `soma_resolve` writes its address there while Soma is the hero, and
`visitor_store` calls it if non-zero. It is 0 with Samus as the hero, before the first frame, and in every image
without `--hero-units` (`visitor_store` is then compiled empty under `AOF_HERO_UNITS` 0, so the existing images are
unchanged).

**Order at an exit** (rule 2): `kernel_save_clear_live`, Fusion writes its live slot, the visitor's record is
written, `kernel_save_mark_live`, `kernel_handover`. **At a save:** the record, `kernel_save_commit_begin`, Fusion's
own write of its committed slot, `kernel_save_commit`.

**The host's own hero (H2).** Samus's variables are left as they were at the arrival: a hit on Soma restores
`gEquipment.currentEnergy` the same frame (the test unit's rule), and nothing else of hers is written. VERIFIED: her
16 bytes of `gEquipment` are byte for byte in Fusion's committed slot after a save and in its live slot after an exit,
and in RAM after a restore and two arrivals. Fusion's world state (maps, events, doors) is saved and resumed by
Fusion's own code as before (the slot write is the same code; the visitor only adds a record). Samus's position in
the slot is Soma's (he moves her body); the next arrival replaces it, and a Continue puts the hero on the save pad,
which is where both stood.

## 4. What the visitor can and cannot do in Fusion, as built

| | As built |
|---|---|
| Arrive | every Fusion arrival, Continue and restore; placed by Fusion's arrival code; under a low ceiling he starts crouched (14 px); VERIFIED in the save room, the Sector 1 tube, room 48, and four one-block passage arrivals |
| One-block (16 px) passages | crouched arrival, then slide (DOWN+A, repeated). VERIFIED by a scratch run (not a check): md-s2-passage-s2, md-s2-passage-b-md and md-s6-passage-s6 he slides out of; **md-s2-passage-md (Reactor Silo, room 55) is blocked by breakable blocks right of the arrival**: not tried with his weapons; listed for the randomizer (H6) |
| Moves | walk, jump, crouch, slide, back-dash (granted), three weapon classes, thrown soul (5 MP); double jump not granted (a soul; the record's soul bits are not read) |
| Combat | H4 numbers (section 5); hatches open to his swing; door, elevator and pad sequences run on Samus's code |
| Pickups | Fusion's own: a tank or ammo he touches goes to Samus's equipment (Fusion's code), not to him; X parasites refill Samus. The study's four refill hooks are not built. **This changes Samus's `gEquipment`** if he takes an item: listed against H2 (the item is a world fact; who benefits is a lead decision, `port-soma-hud-menu.md` D-items) |
| Experience, level-ups, drops | none: Fusion has none for him |
| Save | station save is a commit; his record joins it (VERIFIED). Fusion's save-pad animation shows on Samus's code with his palette |
| Death | Fusion's death sequence drawn as him, the restore, Continue as Soma with the checkpoint's HP (VERIFIED). Still: no Aria death animation, the stray piece at his feet (test unit defects) |
| Continue | Fusion's loading-save pose runs about 5 s and then waits for a direction, as for Samus (measured: animation frame 27 after 75 frames) |
| Pause / menu | no menu of his own: START opens Fusion's map screen (game mode 3) and a second START returns to play with him still the hero (VERIFIED by the verifier, mars and mars-demo, section 12); the status screen shows Samus's data (not looked at) |
| Soft reset | the kernel's (unchanged): A+B+START+SELECT as Soma reaches the new/continue screen, whose file line says SOMA; Continue on an unsaved file starts again in the castle as Soma (VERIFIED by the verifier on mars-demo, section 12) |
| Sound | Fusion's own sound effects for Samus's actions; his swings make Fusion's sounds where Samus's code runs; Aria's effects are not played (the xsound prototype is not wired in) |
| HP and MP | from his record; written back at exits and saves. **A first visit with no valid record writes nothing**: the unit cannot build Aria's 0x190-byte player block (level, stats, equipment, souls) from nothing, so a fresh visitor's HP and MP last only until he leaves. In the game as played, Soma always comes from the castle (New with SOMA starts there), so this happens only until the Aria side writes his record at its exits (contract rule 2 for Aria, not this stage's files) |
| Max HP / MP | read from the record (kept in `SomaHero`), not yet used as caps (nothing heals him) |

## 5. Decision H4's numbers (`src/soma/numbers.h`)

| Name | Value | Meaning, source |
|---|---|---|
| `SOMA_FRESH_HP`, `SOMA_FRESH_MP` | 320, 120 | a first visit with no record; 320 VERIFIED in Aria by soma-fix, 120 ASSUMED |
| `SOMA_DMG_IN_NUM / _DEN` | 1 / 1 | c = 1.0: Fusion's damage read as an Aria ATK |
| `SOMA_DEF` | 11 | Soma's DEF at level 1 stands in for his real DEF (not in the record; ASSUMED for other levels) |
| damage in | `max(1, 2 x c x D - DEF)` | Aria's DamagePlayer rule (vanilla Aria 0x08021654, `port-soma-hud-menu.md` 3) |
| `SOMA_DMG_OUT_K` | 10 | his swing's ATK / 10 into Fusion health, remainder carried per sprite slot (unchanged from soma-all) |
| `SOMA_SOUL_MP` | 5 | MP per thrown soul |
| `SOMA_VISITOR_ABILITIES` | 0x03 | back-dash and slide (ASSUMED innate in Aria; soma-fix could not start either in its Aria runs: unresolved) |

What argues against them: D is Fusion's damage **after Samus's suit and capped by her current energy** (the drop of her
energy is all `soma_set_pose` can see), so a hit bigger than her energy at the arrival (99 at the start) is capped,
and her suit upgrades reduce his damage. Reading the sprite's own damage needs a hook on
`SpriteUtilTakeDamageFromSprite` (not built). Bosses use the same K.

## 6. Checks and their mutation results

`tools/emu_checks/soma_visitor.py`: `soma-visitor`, `soma-visitor-mars`, `soma-visitor-mars-demo` (one tracer session
each, about 5 s; steps A-H in the module's docstring). `tools/emu_checks/soma_native.py`: `soma-native`,
`soma-native-mars` (two sessions, about 6 s).

What makes them more than a comparison with our own record: the record is built by the check from Aria's own player
block in RAM, carried through the kernel and the chip, and read back by the unit; Samus's `gEquipment` is found in
Fusion's own slots on the chip; `soma-native` compares with an image without the port, whose Fusion is the base's own
code.

| Mutation | How | Result |
|---|---|---|
| `SOMA_VISITOR_MUTATE=resolve-off` | `soma_resolve` returns at once (bx lr written into the built image) | `soma-visitor` FAIL, 17 problems (B: the switch is 0 at the first lit frame, Samus plays) |
| `SOMA_VISITOR_MUTATE=store-off` | `soma_hero_store` returns at once | FAIL, 4 problems (D: committed record not as saved; E: after the death HP 123; F: live record not as left) |
| `SOMA_VISITOR_MUTATE=host-energy` | the check lowers Samus's energy by 1 while Soma plays (a port touching the host's hero) | FAIL, 4 problems (D, E, F, G: her `gEquipment` not in the slots / RAM) |
| `SOMA_NATIVE_MUTATE=switch-on` | the switch set at the first lit frame with Samus active | `soma-native` FAIL (screens, EWRAM, VRAM, palette, OAM, IWRAM, chip, crossing) |

`soma-native` tolerates, and reports: differences in 0x03007C00-0x03007F9F (stack residue: the kernel's hero call runs
on Fusion's System stack once per start-up) and words in IWRAM that are return addresses into the Fusion hook unit in
both images (it is 32 bytes longer with `visitor_store`; measured: 0x03000D5C-0x03000D7D, the unused tail of Fusion's
interrupt-code area (INFERRED: gInterruptCode is 0x200 bytes at 0x03000BE8, mf linker.ld), holding 0x09800A08 against 0x09800A28 and so on). The unit's own state with Samus active is zero
apart from its resolve marker (0x03006120) and 0x0300607C (the drawing state the test unit also wrote).

## 7. Costs

- Per frame with Samus the hero: one byte test in each hooked routine, plus the test unit's flag-clear paths (measured
  there as identical output; time not measured). INFERRED: tens of cycles.
- Per frame with Soma: the test unit's movement and drawing, not measured in this stage (soma-all did not measure them
  either).
- Per start-up: one `kernel_hero_active` and, for Soma, one `kernel_hero_read` plus a CRC-16 over 0x1A0 bytes (about
  320 bytes of System stack in the kernel calls). Per exit or save as Soma: one read, one CRC-16 and one
  `kernel_hero_write` (about 430 bytes of stack; time not measured, INFERRED a few milliseconds, inside the black of
  the exit or the save banner).
- ROM: 8,172 bytes in `soma_unit`; the Fusion hook unit grew 32 bytes.

## 8. How it was run, and the private tree

`--hero-units` builds both hero units. For most of this stage the other stage's `src/samus` did not link (undefined
`sm_*` symbols, retried once), so development ran in a private copy of the tree, `build/soma-ship/tree` (git-ignored),
with `src/samus` replaced by an empty stub unit. At the end the real tree linked again and everything was re-run there:
the five Soma checks and the full suite (75 of 75, `build/soma-ship/real-all.log`). One run in between failed to build
because the Samus unit then patched Aria's SoftResetCheck, which the test unit hero-probe also patches; `soma-visitor`
needs hero-probe for its hand-overs, so it now reports a SKIP with the build's message if that overlap comes back
(never a pass). The Samus unit had dropped that patch by the final run.

```sh
# in a tree where both hero units link:
python3 tools/build_combined.py --hero-units --fusion-base mars --out-dir build/soma-ship/img-mars
python3 tools/test_emu.py --out build/soma-ship/test --jobs 5 soma-visitor soma-visitor-mars soma-visitor-mars-demo soma-native soma-native-mars
SOMA_VISITOR_MUTATE=store-off python3 tools/test_emu.py --out build/soma-ship/mut-store soma-visitor
SOMA_NATIVE_MUTATE=switch-on python3 tools/test_emu.py --out build/soma-ship/mut-switch soma-native
```

## 9. Contract for integration

- Build with `--hero-units`. The Makefile targets do not pass it yet (`m3-hero-kernel.md` 6: the lead's integration
  stage turns it on).
- The Soma unit takes over in Fusion whenever `kernel_hero_active()` is Soma at a Fusion start-up; nothing else is
  needed from the kernel or the Fusion hook unit.
- **The Aria side must write Soma's record at its exits and statues** (contract rules 2 and 3 for the native hero);
  until it does, Soma arrives on the station fresh every time and his HP and MP there are not kept. When it does, it
  must also read it back at its arrivals (rule 1), or what he lost on the station is not seen in the castle.
- **Samus's record in Fusion** (rule 1 and 2 for Fusion's native hero: `fusion_samus_from_record` and writing her record
  at exits and saves) is not built here. It belongs in `src/fusion` beside `visitor_store` and is the next step for
  whoever owns Fusion's native side.
- IWRAM 0x03006000-0x0300613F belongs to the Soma unit in Fusion; 0x03006124 is the store word `src/fusion` calls.
- The hero-probe test unit can now be combined with the Soma unit (the mailboxes no longer overlap).

## 10. What other documents should now say (not this stage's files)

- `README.md`: Soma plays the station as the visitor when chosen at New (with `--hero-units`), on all three Fusion
  bases; `src/soma` is the shipping unit, `soma-all` stays as the test unit.
- `CLAUDE.md`: the emulator check count (75 in the tree at 15:46 with both hero stages' checks; this stage adds five:
  `soma-visitor` x3, `soma-native` x2), 164 unit tests.
- `architecture.md`: the Soma unit's IWRAM range in Fusion (0x03006000-0x0300613F) in the RAM map, and the store word.
- `docs/README.md`: index this document.
- `port-soma-all.md`: the HUD mailbox defect is fixed in the shipping unit (not in the test unit).

## 11. Decisions made here, and what argues against them

1. **Resolve lazily on the first update of a start-up**, not from `fusion_arrive`: the units cannot call each other,
   and this needs no Fusion patch. Against: it depends on Fusion clearing 0x03006120 at every start-up (VERIFIED for
   arrivals and the restore; a start-up that did not clear it would keep the previous hero's state).
2. **A fresh visitor writes no record.** Against: his HP is lost at the first exit when the Aria side has not written a
   record. For: a made-up player block would hand Aria a level-0 Soma with no stats.
3. **H3 does not apply here** (it is Aria's selector); the Fusion side uses the test unit's switch byte, set from the
   kernel.
4. **Back-dash and slide granted** to every visitor (ASSUMED innate; see section 5).
5. **The mailbox moved** into the unit's IWRAM; the test unit keeps 0x03007FE0.

## 12. Independent verification (soma-ship-verify)

An adversarial verifier rebuilt the images (`--hero-units`, vanilla and mars, output under `build/soma-ship-verify/`),
read the new code and its disassembly, re-ran every command of section 8 that does not need the author's private tree,
and played short tracer sessions. Everything ran in mGBA 0.10.5 with its HLE BIOS; nothing on hardware.

**Re-run, as claimed (VERIFIED):** soma-visitor, -mars, -mars-demo and soma-native, -mars pass (5 s to 8 s each; 118,030
chip stores and 0 violations per soma-visitor session). The mutations `store-off` and `resolve-off` make soma-visitor-mars
fail (4 and 18 problems). The whole suite into the verifier's folder: 75 PASS and 2 FAIL; the two failures are
samus-in-aria-edges and samus-in-aria-edges-mars, the Aria-side stage's own checks (Samus in the castle: her menu and a
hit-then-crossing), which that stage is still working on; nothing in them runs the Soma unit (INFERRED from the check's
steps: Samus is the hero throughout).

**Read in the disassembly (VERIFIED, mars image):** `soma_resolve`, `soma_hero_store`, `visitor_store` and
`fusion_leave` are Thumb, push and pop balanced, call the kernel through `bx r3` veneers with the Thumb bit set in the
literal, and keep every register `fusion_leave` needs after the call (r4, r5, r7 are callee-saved; r5 = 0x1200 is the
SramCheck length). Fusion's start-up clears IWRAM 0x03000000-0x03007DFF (mf `init_game.c` and `softreset.c`,
`DMA3_FILL_32(0, IWRAM_BASE, IWRAM_SIZE - 0x200)`), which covers 0x03006000-0x0300613F; Fusion's System stack starts at
0x03007E60 (mf `crt0.s`), 7.4 KiB above the unit's RAM.

**Found and repaired: his HUD during an elevator arrival.** Fusion's elevator boundary ends are the most common
station arrivals (14 of them). On one, the body rides in on Samus's code and then waits in the facing pose (0x39) for
a direction. `soma_update` filled the HUD mailbox only after the ride branch, so through the whole ride and the wait the
HUD showed Fusion's ENERGY box with Samus's 99, while the body on screen was Soma (seen in the screenshots on vanilla,
md-s1-elev-s1, and on mars, md-s1-elev-md; mars's pause and unpause showed the same). The same applied to every other
stretch on Samus's code (pads, the loading-save pose after Continue). Fix: `src/soma/soma.c` sets the mailbox (BOX[0] = 1,
HP, MP) right after the switch test, before the ride branch. New check **soma-elevator** (vanilla md-s1-elev-s1),
**soma-elevator-mars** (md-s1-elev-md, riding up) and **soma-elevator-mars-demo**: the switch stays set from the first
lit frame through the ride and the facing pose; the HUD's label and digit tiles (OBJ tiles 0x50-0x52, 0x71-0x72) during
the ride equal the ones the game draws after he walks off; after walking he is still in the arrival room. Mutation
`SOMA_ELEVATOR_MUTATE=hud-late` builds with the define `SOMA_MUT_HUD_LATE`, which leaves the new mailbox stores out:
soma-elevator-mars then FAILS on all 14 sampled frames (VERIFIED). The three pass with the fix, and the five checks of
this stage pass again after it (VERIFIED).

**Tried and found working (VERIFIED by scratch runs, `build/soma-ship-verify/probe.py`, not checks):**
- Elevator ride-in with the switch set: he does not fall out of the room (soma-all's old fault does not reproduce);
  riding down he steps off the platform to the floor 3 blocks below, as Samus would.
- Pause on mars and mars-demo (map screen, back to play, switch still set).
- Soft reset as Soma (mars-demo) reaches the kernel's screen; Continue on the unsaved file enters the castle start
  (0x8003) as Soma.
- Death as a fresh visitor with no checkpoint (vanilla): Fusion's death drawn as him fading to white (no garbage seen),
  game mode 8, then the kernel's restore starts the castle again as Soma.
- H2 against the game rather than our record: Samus's gEquipment at a Samus-hero arrival into s1-save-room equals the
  one soma-visitor step B reads under Soma, byte for byte, on vanilla and mars (the check itself only compares B with
  later steps of the same run).

**Noted, not changed:**
- The record buffer EWRAM 0x0203E800 lies inside Fusion's EWRAM mirror of file C's backup slot (0x0203DC00-0x0203EDFF,
  mf `sram_pointers.c`). File C is unusable in this save layout and the F1 firewall drops its chip writes
  (m1-shared-save.md), so a store there is harmless today (INFERRED). A check that compares Fusion's file-C mirror with
  the chip (save-ownership does, without hero units) would see the difference after a Soma exit or save.
- Real play still gives a fresh visitor on every arrival (no Aria-side writer of his record), as section 4 says.
