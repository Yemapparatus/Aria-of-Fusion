# Review: feasibility-character-swap.md

Reviewer key: `character-swap-review`. Date: 2026-11-10. Adversarial review of
`docs/design/feasibility-character-swap.md` (the "study").

Inputs: the study in full; `00-lead-directives.md`; `gameplay-loops.md` section 2; `architecture.md` (swap, SRAM and
slot sections); `review-combined-rom.md`; `review-soma-in-fusion.md`; `feasibility-samus-in-aria.md` (OBJ slot plan);
the study's spike scripts, ROMs and logs under `tools/spikes/character-swap/` and `build/character-swap/`.

What I ran:
- Disassembly (DS `rom-query.mjs`) of `Clear_Blue_Soul_Entities` 0x0802DFF0, `CreatePlayerHPDisplay` 0x080430B0,
  Julius create 0x08014720, `0x0803AFB8`, `LoadOBJTilesGfx` 0x0803B800 and `0x0803B980`.
- A re-tabulation of the study's own v0/v1 logs, `special.json` and `midair.json` (no re-run needed, the raw traces
  are kept).
- One new experiment, `tools/spikes/character-swap-review/slot_pressure.py`, on the study's unchanged v1 ROM. Output:
  `build/character-swap-review/slot_pressure.json` and two screenshots. 5.7 s wall time.
- mf `src/samus.c` characters 100,000 to the end (245,788), read on GitHub raw, for SELECT.

Tags: VERIFIED (measured or read here), INFERRED, ASSUMED.

---

## Verdict

**Holds with changes.** The core result stands: Aria can replace its player entity mid-room inside one frame by
re-running `Init_Player_Entity` with bookkeeping around it, and the study's v1 bookkeeping removes the entity and
player-block damage. But four things in the study need to change before it guides implementation:

1. **It conflicts with the lead's latest direction.** The lead chose **one body** and said not to design, build or
   spend save space for the two-body mode. The study recommends the two-body variant (recommendation 6), budgets
   1-2 agent-weeks for it, puts park records into the save model (section 4) and the shared block, and lists spike
   CS-8 and decision D7. All of that must be removed or moved to an appendix marked "not requested".
2. **The OBJ VRAM problem is bigger than a "leak".** A mid-room swap must obtain OBJ slots that the room load
   already handed out under the *outgoing* hero's reservation. When they are taken, Aria's create neither fails nor
   refuses: it draws the incoming hero from wrong tiles. VERIFIED by the new experiment (below). This is a
   correctness problem for every Samus swap in the castle (Samus is planned on B+F+A+E, Soma reserves only E+F),
   and it is not on the study's predicate list or in its effort.
3. **The CS-1 fix plan rests on a misread function.** `0x0803AFB8` is not an allocator. It looks up an
   already-loaded graphics entry in a list and returns its data or -1. Freeing what it returns on swap-out would free
   graphics that other objects (the HUD, for one) share.
4. **Several "VERIFIED" items are weaker than labelled**: the mid-air test, the R-press consumption, and the reason
   given against L+R.

The effort figure (3-5 agent-weeks for both swap services) is low; 5-8 is more defensible (see Required changes).

---

## Confirmed

| # | Study claim | How I checked | Result |
|---|---|---|---|
| C1 | `Clear_Blue_Soul_Entities` 0x0802DFF0 returns at once unless JuliusMode is 0 | Disassembly: loads `[0x084F0B14]` + offset, `ldrb`, `cmp r0,#0`, `bne 0x0802E096` (the epilogue) as its first work | VERIFIED |
| C2 | `CreatePlayerHPDisplay` 0x080430B0 allocates a new HUD entity in 0x16-0x19 on each call | Disassembly: `GetEntitySlot(0x16, 0x19, 0x0804306D)` at 0x080430B8; the update literal is at 0x08043104 | VERIFIED |
| C3 | Julius's create writes the shared player block and spawns the slot-0x11 helper | Disassembly of 0x08014720: `EquipInitialItems` ×3 (0x080147C4/CC/D4), `FUN_08032ADC(5,1)`, `DeleteEntity(slot 0x11)` at 0x08014810 then `GetEntitySlot(0x11,0x11,0x080344F1)`. It **also** stores the word 0x00008000 to `0x02013260` (0x08014798) and zeroes the 8-entry soul list at `0x02013144`. The study's table omits the 0x02013260 word write, but its v0 diff shows 0x02013261 changing | VERIFIED, with that addition |
| C4 | v0 leaks Julius entities and corrupts the block; v1 is clean on both | Re-tabulated `v0/log.json` and `v1/log.json`: v0 slot counts after Soma returns grow 5 → 7 → 9 → 11 → 13; v0 block diffs at 0x02013268/69/6C/96 persist; v1 returns to 2 occupied slots and an empty diff every time | VERIFIED from the study's data |
| C5 | 20 rapid swaps leave no entity or block residue | `special.json` c: slots {0, 0x16}, block diff empty, OBJ table identical before and after | VERIFIED from the study's data |
| C6 | No lag frame around a swap; 35-53 scanlines of work | `v1-summary.json`: hook counter 10/10 in the 10-frame window that includes the swap frame; VCOUNT pairs (216,41) (217,24) (216,24) (7,47) (225,33) (2,43) (224,31) | VERIFIED for Soma/Julius in two light rooms only |
| C7 | A hit-frame swap cancels knockback and grants no i-frames | `special.json` d: HP 308 at the hit, 296 on the first traced frame after the swap, state 0x0C again from frame 2 | VERIFIED from the study's data |
| C8 | The HUD hook is paused during the area banner | `waitedForHook` 117 for `r2-1` | VERIFIED from the study's data |
| C9 | Fusion's `samus.c` does not read SELECT | Read mf `src/samus.c` chars 100,000-245,788 (the study read 0-100,000): no `KEY_SELECT` | VERIFIED for `samus.c`. Fusion's pause/status screen and the MARS patches are still unchecked |

---

## Refuted

| Claim | Why |
|---|---|
| "Julius's create allocates 4 OBJ VRAM slots (A-D) that are never freed" read as a **leak**, and the 1-2 day fix "record the handles that `0x0803AFB8` and `0x0803B800` return and free them with `0x0803B980`" (section 8, CS-1) | (a) It does not grow. Over 10 Julius creates (`special.json` c) and across the tour, the table stays at the same A-D; it is a fixed residency, not an accumulating leak. (b) `0x0803AFB8` is a **lookup**: it walks a list (head at EWRAM+0x11072, 0x14-byte nodes at +0xFED4, next index at +0xFEC6) comparing the graphics pointer, returning the node's data or -1 (VERIFIED by disassembly). `CreatePlayerHPDisplay` uses it for the HUD graphics `0x081C15F4`. Freeing its return value would free shared graphics. (c) The study's table 1.1 says Julius's second graphics (`0x081FA2B8`) go "via 0x0803AFB8"; the disassembly shows `bl 0x0803B800` at 0x080147EA. So the ownership model behind CS-1 is wrong as written; the real allocator path is under `0x0803B800` (type-dependent: `0x08039E90`, `0x0803A1E8`, `0x0803A544`) |
| "The swap handler consumes the R press, as the spike consumed SELECT (VERIFIED)" (6.2) | The spike's hook runs in the HUD entity (slot ≥ 0x16), after slot 0 has already updated that frame (the study itself shows the new hero first updates in frame N+1). Clearing SELECT worked because the map check runs after the entity pass; the R press is read by the player's update, which has already run. The SELECT result does not transfer to R (INFERRED from the update order). Whether clearing a bit in 0x02000016 suppresses Soma's guardian at all, if his update reads a private edge, is untested. Mark it ASSUMED until CS-3 |
| "An L+R chord is unsafe because holding L+R while Fusion boots opens the erase menu" | review-combined-rom R4 already requires disabling that boot branch on every warm entry, because a Samus player holds L (diagonal aim) and R (missiles) through tubes in ordinary play. After that patch the boot argument is gone. L+R is still a poor chord, but for gameplay reasons: in Fusion L+R is a normal combat input, and in Aria L/R are backdash and guardian. The conclusion stands; the stated reason does not |
| "A swap made mid-jump zeroes the vertical velocity" as evidence about **mid-air** swaps in general | The only real mid-air trace (`midair.json`) bumped a ceiling at y=96 four frames into the jump; vy was already +0.16 px/frame (falling slowly) at the swap. The tour's "mid-air swap" (`swap_run.py`, y=143, state 0, vy 0 throughout) and `special_states.py` case (a) (y=114, vy 0 throughout) never left the ground. So "velocity zeroed, falls and lands" is shown only for vy ≈ 0. A swap at full rising speed (-4.7 px/frame) is untested. The momentum-carry exploit row ("already closed, VERIFIED") is therefore not established for the case that matters |

---

## Not established

- **That the incoming hero's graphics always load.** See missed risk M1; the study never tested a room with few
  free OBJ slots.
- **Fusion swap cost and mechanism.** "gCharacter flip plus a stash, about 1 frame" is a design on top of a Soma
  proxy that review-soma-in-fusion says has not run (N1) and has no proven RAM budget (N2). Nothing on the Fusion
  side is measured.
- **Julius correctness under v1.** v1 restores Soma's whole 0x190-byte block after Julius's create, so Julius plays
  with Soma's equipment bytes, ability bits and the 0x02013260 word. The study shows he moves and whips; it does not
  show he is a correct Julius (subweapon, abilities). Only matters if D6 keeps Julius.
- **Map on SELECT release.** Needs a patch to Aria's in-game map trigger; not located or tested.
- **Double-jump and other per-airtime counter resets.** INFERRED in the study; the start file has no souls.
- **Soul entities outside slots 0x01-0x11** (bullet-soul projectiles, familiars). The purge is a slot range; souls
  were never equipped in any run.
- **Cutscene branch claim.** The Mina trigger may be walk speed, as the study admits; CS-7 is required.
- **Fusion SELECT use in the pause/status screen and in the MARS patches.**
- **Crossing serialisation target.** Section 4 sends both hero records to "the Aria live struct / Fusion live
  struct" in SRAM (combined-rom 5.2). review-combined-rom M1 shows Fusion's boot erases SRAM 0x0200-0x6DFF and other
  blocks on every entry into Fusion. The records must live where R1 shows they survive; the study does not say where.

---

## Missed risks

**M1. Mid-room OBJ VRAM contention (new experiment, VERIFIED in a simulated case).**
`slot_pressure.py` on the study's v1 ROM, start room, Soma → Julius:
- Control: table before `UUUUUUUUUU....UU` (room 0-9, Soma E+F), after `UUUUUUUUUUUUUUUU`; tiles in slots A-D change;
  Julius renders correctly (`build/character-swap-review/control-julius-attack.png`).
- Full: slots A-D marked used in `0x02012FF0` first (as a room whose enemies took them would). After the swap the
  table is unchanged, **no slot's tiles change**, Julius's entities (0x00, 0x02-0x0B, 0x11) are all created, the
  runner reports `ok`, and Julius is drawn **as a garbled sprite from wrong tiles**
  (`build/character-swap-review/full-julius-attack.png`).

So the create path has no failure signal: it silently renders garbage, and in a real room it would draw from enemy
tiles. Room loads reserve OBJ slots only for the hero active at load time, so this hits every swap whose incoming
hero needs more or different slots than the outgoing one: Soma → Samus (E+F → B+F+A+E) in any castle room whose
enemies reached A or B. Caveat: the "used" marks were faked; a census of real rooms is needed to know how often
(INFERRED: vanilla room 1 alone already uses 12 of 16). Remedies: reserve the union of all heroes' slots at every
room load (fewer enemy slots for everyone), or a `no_vram` refusal predicate computed from the live table, or
re-layout. The predicate table, CS-1 and the effort must include it. The same applies to palette rows (the study
notes Julius already overwrites rows 2-3).

**M2. Status cure by double swap.** `Init_Player_Entity` calls `Reset_Player_Statuses(7)`, and the study drops the
outgoing hero's statuses. Swap out and back cures poison, curse and petrify (INFERRED from the call; untested). The
exploit table omits it. Fix: keep statuses in each hero's record, or refuse while a status is active.

**M3. The panel's swirl is engine work.** gameplay-loops 2.4 sets a ~20-frame swirl "during which you can be hit"
as the visible cost. The study's swap is one frame. A transitional state (who has the hitbox, which sprite shows,
what input does) is unspecified and uncosted.

**M4. Deleting the running HUD entity from inside its own update.** The spike deletes the entity whose update is
executing, then allocates a new HUD that may land in the same slot within the same entity pass. It worked here; the
production main-loop hook avoids it, but nothing should be built on the HUD hook.

**M5. Measured rooms are light.** CPU (35-53 lines) and OBJ use were measured in two quiet rooms with the Soma and
Julius creates. A Samus create (bigger graphics, state block init) in a busy or boss room is the case that can
drop a frame; this belongs with architecture SP-13.

**M6. Flipping JuliusMode for the swap.** The spike swaps by toggling the mode byte that about 32 sites read live
(pickups, candles, cutscenes). For Samus, architecture AD-13 option (c) keeps JuliusMode at 0 and selects the hero
through a separate byte. The study should state that the swap writes the hero selector, not JuliusMode, or every
live JuliusMode reader becomes part of the swap's behaviour.

---

## Missed alternatives

**A1. Same-room reload as the bring-up path (fallback).** Aria already has an in-engine teleport
(`TeleportPlayer` 0x08011F44, about 10 frames per the combined-rom study). Re-entering the current room with the new
hero active, spawning at the saved x/y, would recreate cutscene events, pickups and OBJ slot allocation under the
incoming hero's own reservation, which fixes M1 and the stale-object problem by construction. It costs a room
reset (enemies respawn) and ~10 frames under the swirl. It is unsuitable mid-boss, but it is a cheap fallback for
rooms flagged `deferUntilEvent` or when the live slot table cannot host the incoming hero. The study dismissed only
a full engine warm-reboot, not this.

**A2. Always reserve the player OBJ union.** Make every room load reserve the slots of every hero the mode allows
(B, E, F, A). Simple and removes M1 at the cost of enemy-graphics headroom; samus-in-aria S5 should measure whether
rooms can afford it.

---

## Required changes

1. **Remove the two-body variant from the recommendation**, the save model (park records in section 4 and the
   shared block), the effort, CS-8 and D7, per the lead's "One body" directive and its Reading. Keep at most a short
   appendix saying what it would add if the lead asks.
2. **Add OBJ VRAM and palette contention** (M1) to the swap service: a live-table check before the create, a
   `no_vram` refusal predicate or a union reservation (A2), and a census spike over real rooms. Extend CS-1's
   success criterion to "incoming hero renders correctly in a room whose enemies hold the slots".
3. **Correct CS-1 and section 8 item 1:** `0x0803AFB8` is a graphics lookup, not an allocator; the second Julius
   graphics load goes through `0x0803B800`. Specify ownership as "handles allocated through `0x0803B800` during the
   create", and check whether the allocator dedupes/refcounts before freeing anything.
4. **Downgrade three labels:** R-press consumption (ASSUMED until CS-3, needs the main-loop hook before the player
   update); mid-air velocity (shown only for vy ≈ 0; add a rising-speed case to CS-3 or CS-5); the L+R rejection
   reason (gameplay, not boot, since R4's boot patch is mandatory anyway).
5. **Add the status-cure exploit** (M2) to section 7 and statuses to the per-hero record.
6. **State where hero records go in SRAM** given review-combined-rom M1 (Fusion boot erases most of SRAM), or defer
   to architecture's slot-role table explicitly.
7. **Say the swap writes the hero selector (AD-13), not JuliusMode** (M6), and list the swirl (M3) as engine work.
8. **Raise the effort:** the study's own CS-1..CS-7 spikes sum to about 4-6 agent-weeks before production code,
   and M1 adds a census and a reservation change. 5-8 agent-weeks for both swap services is more defensible than 3-5.
9. Consider A1 (same-room reload) as the documented fallback for event rooms and slot-starved rooms.

---

## Experiments

| What | Command | Result |
|---|---|---|
| Disassembly | `node DS/tools/re/diamond/rom-query.mjs --rom <aria> dis/fn` at 0x0802DFF0, 0x080430B0, 0x08014720, 0x0803AFB8, 0x0803B800, 0x0803B980 | C1-C3; refutation of the CS-1 handle model |
| Log re-tabulation | inline `python3 -I` over `build/character-swap/v0|v1/log.json`, `v1-special/special.json`, `midair.json` | C4-C8; mid-air refutation |
| OBJ slot pressure | `python3 -I tools/spikes/character-swap-review/slot_pressure.py` (5.7 s, 2 runner processes in sequence) | M1 |
| mf source | GitHub raw `src/samus.c` from 100,000 | C9 |

Not checked: Fusion pause screen and MARS input use; real Aria rooms whose enemies occupy A-D; a rising-speed
mid-air swap; any Soma soul state; Aria soft-reset chord.
