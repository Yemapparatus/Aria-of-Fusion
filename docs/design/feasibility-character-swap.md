# Feasibility: changing the active character at any moment, in either world

Study key: `character-swap`. Date: 2026-11-10. Inputs: the lead directives (`00-lead-directives.md`, which outrank
this study); `feasibility-samus-in-aria.md`, `feasibility-soma-in-fusion.md`, `feasibility-combined-rom.md`,
`feasibility-randomizer-core.md` and their four `review-*.md` files; `gameplay-loops.md` sections 2 and 6; research
reports 00, 01, 03, 10 and 12; disassembly of the lead's Aria dump; mf `src/samus.c` (first 100k characters) and
`src/in_game.c` read on GitHub; 6 emulator runs (each under 5 s of wall time).

Tags: **VERIFIED** = measured here, or read at the cited source. **INFERRED** = reasoned from verified facts.
**ASSUMED** = not checked. Addresses are vanilla GBA bus addresses. In the combined image every Aria ROM address moves
by +0x800000 (combined-rom study). RAM addresses do not move.

Spike scripts: `tools/spikes/character-swap/`. Outputs (git-ignored): `build/character-swap/`. Nothing here contains
ROM bytes.

---

## Verdict and recommendation

**Verdict: feasible, with major risk.** The in-place swap mechanism is cheap. The risk lies in the details around it:
resource ownership, state that the engines keep in shared places, and special objects that decided "who the hero is"
before the swap happened.

**The spike worked.** Aria swapped Soma and Julius in place, mid-room, with no crash or lag:
- **Where:** 3 rooms, including a door crossing as the swapped-in hero.
- **How many:** more than 30 swaps, including 20 back-to-back (one every 3 frames).
- **Cost:** the work fits inside a single game frame. It took 36-53 scanlines (16-23% of a frame), and no frame was
  dropped.
- **What it is:** about 40 lines of armips at the per-frame hook. VERIFIED.

**Naive reuse of the engine's create path broke four things.** All are VERIFIED, and all are typical of what the
production swap must handle:
1. **Entity leaks.** Julius's create spawns his whip and helper entities in slots 0x02-0x0B and 0x11. Swapping back
   left 2 entities and the slot-0x11 helper behind, plus 2 more per round trip. After about 7 round trips the weapon
   range 0x02-0x10 would be full.
2. **Shared player block overwritten.** Julius's create writes 4 bytes of the shared player save block:
   - equipment `0x02013268`/`69`/`6C`;
   - ability-equip bits `0x02013396` (sets 0x20).

   Soma kept those values after swapping back.
3. **OBJ VRAM leak.** 4 OBJ VRAM slots (A-D) that Julius's create allocates are never freed. They stayed allocated
   through two later room loads.
4. **Stale scripted objects.** Objects created before the swap keep the old hero's script. A cutscene event chose
   its branch at room load, and a swapped-in hero then met that branch. INFERRED from the run.

**Fixes 1 and 2 are proven.** Purging slots 0x01-0x11 and saving and restoring the player block around the create
(variant v1) fixed both, VERIFIED. Fix 3 needs the allocation handle and is not done.

**Recommendation:**
1. **One swap service per engine with a common contract.** Do not call the stock create path bare. The service:
   - (a) checks a refusal and deferral predicate;
   - (b) snapshots the outgoing hero's persistent record;
   - (c) releases everything that hero owns, from a per-character resource list (entity slots, OBJ VRAM slots,
     palette rows, affine slots, live projectiles);
   - (d) creates the incoming hero from its own persistent record at a placement that passes the safe-placement test;
   - (e) redraws the HUD.

   The same service handles a crossing, where (b) goes to SRAM.
2. **Run swaps from a main-loop hook with a request queue, not from the HUD entity.** The HUD hook stops while the
   area-name banner is up (VERIFIED: 117 frames).
3. **Keep each hero's persistent state in its own record.** Do not keep it in "the" player block. Aria's block
   `0x0201325C` is one block that Soma and Julius share today.
4. **Swap input:** hold SELECT and press R, with Aria's map moved to "SELECT released alone". In the pause menu, a
   "Swap" entry as fallback.
5. **Rule:** the engine implements "swap anywhere, mid-room". Modes restrict it through one table of predicates
   (section 2.4). The default deferral is "until grounded", for logic reasons (section 7).
6. **Two-body variant:** costs little extra (about 1-2 agent-weeks on top). It adds a park record per hero, and a
   cross-engine swap that reuses the crossing handoff.

**Effort.** INFERRED, on top of the two character ports and the crossing:
- Swap services in both engines, with refusal and placement: 3-5 agent-weeks.
- Quick-menus: 2-3 agent-weeks per engine.
- Two-body variant: 1-2 agent-weeks.

---

## 1. The in-place swap inside one engine (one body)

### 1.1 Aria: what the engine does today (VERIFIED by disassembly)

`Init_Player_Entity` `0x0801487C` (310 B) is the only bring-up path. It has one caller, the game-start routine
`FUN_0800C5D8` at `0x0800C66C`. In order, it:

| Step | Code | Effect | Swap relevance |
|---|---|---|---|
| 1 | Writes `0x020131BE`=0; `0x020131C8`, `0x020131CC`, `0x020131D0`=-1; `0x0201311C`=0; `0x02013118`=0; `0x020131C0`=0xFF; `0x020131C1`=0xFF | Resets player globals | Harmless mid-room (VERIFIED in the run) |
| 2 | `bl 0x080235C8` | Deletes the 8 weapon entities listed at `0x02013124` (ClearSpriteGFX? `0x0803E6BC`, then `DeleteEntity` `0x08000E14`) | Only the *listed* weapon entities are deleted. Julius's whip root and graphics entities are not listed, so they leak |
| 3 | `bl 0x0802DFF0` Clear_Blue_Soul_Entities | Deletes the soul entities at `0x02013144`; clears passive bits `0x02013260 & ~0x3F00` and player +0x10 bit 9; frees the soul graphics handle `[0x020131D0]` via `0x0803B980` | **Returns at once unless JuliusMode = 0.** A swap must call it *before* changing the mode byte |
| 4 | `GetEntitySlot(0, 0, update[mode])` `0x08000DA0` | Takes slot 0 **only if it is free** (the allocator scans for +0 == 0) | Slot 0 must be deleted first |
| 5 | `create[mode](ent)` through `CallFuncInR1` `0x080DA7A4` | Soma `0x08014628`: LoadOBJTilesGfx `0x0803B800` (`0x080E11D4`), palette `0x082097D4` into row 0, LoadSprite, animation, hurtbox. Julius `0x08014720`: his graphics and palette (`0x0820C028`); `EquipInitialItems` `0x0804B26C` ×3; `FUN_08032ADC(5,1)`; whip (`FUN_080354C8` → slots 2-0x10); a second graphics load (`0x081FA2B8` via `0x0803AFB8`) and palette rows 2-3 (`0x0820C04C`); a slot-0x11 entity (update `0x080344F1`) | **Creates assume a new game.** They write the shared player block, allocate VRAM and spawn helpers with no owner list |
| 6 | Stores the entity at `0x02013110` and `0x02013168` | Enemies target `0x02013168` | Kept by the swap |
| 7 | `Reset_Player_Statuses(7)` `0x08021E50`; z = 0x0E; +0x10 flags; `FUN_08021F18`; `0x02013214`=0x78, `0x02013216`=0x6F, `0x020131B4`=0, `0x02013218..1C`=4/F8/F4/EC/E4 | Status effects cleared | A swap clears poison, curse and petrify (INFERRED from the name; Aria statuses not tested) |
| 8 | `CreatePlayerHPDisplay` `0x080430B0` | **Allocates a new** HUD entity in slots 0x16-0x19 | Without deleting the old one first, every swap leaks one HUD entity, and the 4-slot range fills after 3 swaps (INFERRED; the spike deletes the old one) |

Position, velocity and facing are not set here. The callers set them. A freshly created hero has screen position 0
and velocity 0, because `GetEntitySlot` DMA-zeroes the slot (VERIFIED).

### 1.2 Aria: the swap sequence (proven in the spike, variant v1)

Requested in frame N, executed inside frame N, and the new hero's first update is in frame N+1. VERIFIED.

| # | Step | Aria identifiers |
|---|---|---|
| 1 | Guard: MenuState `0x02000064` == 1; refusal predicate (section 2.4) | |
| 2 | Save screen position +0x40/+0x44 (16.16) and the h-flip bit (+0x58 bit 6) | Facing is +0x58 bit 6 (VERIFIED: the only facing-related flag that changes when Soma turns, besides animation bytes) |
| 3 | If the outgoing hero is Soma: Clear_Blue_Soul_Entities | `0x0802DFF0` |
| 4 | Snapshot the outgoing hero's persistent record (spike: the 0x190-byte block `0x0201325C`) | |
| 5 | DeleteEntity(HUD entity) and DeleteEntity(slot 0) | `0x08000E14` |
| 6 | Purge slots 0x01-0x11: for each live entity, `ClearSpriteGFX?(+0x58 & 0x1F)` if `(u16 +0x58 & 0x101F)`, then DeleteEntity. This is the same per-entity sequence that Clear_Blue uses | `0x0803E6BC`, `0x08000E14` |
| 7 | Write the character byte; call Init_Player_Entity | `0x02013266`, `0x0801487C` |
| 8 | Restore the snapshot (spike: the whole block except the mode byte) | |
| 9 | Restore position and facing | |
| 10 | (Not in the spike) Free the outgoing hero's OBJ VRAM and palette ownership; reload room palettes if rows were borrowed | Handle from `0x0803AFB8`/`0x0803B800`; free path `0x0803B980` |

**Graphics and palette.** The create function loads them synchronously in the same frame. The new sprite and palette
row 0 showed on the next screenshot with correct colours in every case (VERIFIED, `build/character-swap/v1/montage.png`).

**HUD.** It is re-created by step 7:
- The HP number continues, because HP is in the shared block.
- Julius's subweapon icon appears.
- In v0 the icon (a cross) stayed on screen after swapping back to Soma, drawn by the leaked slot-0x11 entity. v1
  removed it. VERIFIED.

**Camera.** Unchanged and continuous, because the camera is separate from the entity (`0x0200A098/9C`). VERIFIED:
the camera values are identical before and after each swap.

**Sound.** Nothing was observed or needed. Sound effects of the outgoing hero are not stopped (ASSUMED harmless).

**Cost (VERIFIED, `REG_VCOUNT` stamped before and after `DoSwap`).**
- Soma → Julius: from line 216 to line 41 of the next frame, i.e. 53 lines ≈ 65k cycles.
- Julius → Soma: 36 lines ≈ 44k cycles.
- The hook frame counter advanced by 10 in each 10-frame window around a swap, so no lag frame occurred.
- A Samus create would add her own graphics load: about 4 KiB of tiles, which is DMA (INFERRED cheap).

### 1.3 Aria with Samus visiting (design, INFERRED from the spike plus samus-in-aria)

The same sequence applies, with `create[2] = SamusAriaCreate`. The samus-in-aria study's 3-entry tables are the only
change to Init_Player_Entity. Differences:

| Concern | Soma ↔ Samus |
|---|---|
| Resources Samus owns | OBJ slots B+F (body) and A+E (beams and missiles); palette rows 0, 2, 3; ≤ 16 projectile-proxy entities in the particle range 0x49-0xCF; the Samus state block (about 2.5 KB) |
| Must release on swap-out | All of them. In particular, live projectile proxies, which are outside 0x01-0x11, so the purge list must be per character, not a slot range |
| Palette-row conflict | Julius's create already loads rows 2-3 (VERIFIED). Samus is planned on rows 2-3. Each create must (re)load every row it uses, and each release must restore room rows it borrowed. Rows 0xA-0xD stay the room's |
| HUD | Re-create through the traits byte: Samus's energy/missile HUD versus Soma's HP/MP |
| Samus runtime state (pose, physics, speed-booster counters, `gPrevious64Positions`) | Discarded on swap-out (one body). Only `gEquipment` + current energy/ammo + beam selection persist (section 4) |
| Arrival pose | From the placement test (section 2.1): standing, crouching or morph ball |

### 1.4 Fusion with Soma visiting (design, INFERRED; no Fusion spike was possible because Soma-in-Fusion does not exist)

Fusion has no player entity to delete. Samus *is* the globals: `gSamusData` 0x03001244, `gSamusPhysics`,
`gSamusAnimationInfo`, `gEquipment` 0x03001310 and so on (report 01). Soma-in-Fusion runs as a "Samus proxy" that
writes his position and a neutral pose into `gSamusData` every frame. So the swap is a **mode flip plus a state stash**:

| # | Samus → Soma | Soma → Samus |
|---|---|---|
| 1 | Guard: `gSubGameMode1` == playing, `gPoseLock` == 0, not in a forced pose (elevator, save/nav/recharge/security pad, data download, Core-X absorption), not during the escape (refusal table) | Same |
| 2 | Stash Samus's persistent fields (`gEquipment` stays in place; beam/missile selection; current energy/ammo are in `gEquipment`) | Snapshot Soma's record (HP, MP, equipped souls; Aria block layout) to his record |
| 3 | Clear Samus projectiles (`gProjectileData` 0x03000960, 16 × 0x20: status = 0), particles and the speed-booster/shinespark state | Delete Soma's weapon and soul instances and his soul-projectile pool; free their OBJ tiles and palettes |
| 4 | Set `gCharacter = SOMA`; `SomaInit(x, y, facing)` from `gSamusData.xPosition/yPosition/direction` | Set `gCharacter = SAMUS`; write `gSamusData` position/direction; `SamusSetPose(STANDING / CROUCHING / MORPH_BALL)` per the placement test; zero x/y velocity |
| 5 | Graphics: Soma's VBlank DMA takes over OBJ tiles 0x00-0x7F (Samus rows 0-3) and palette row 0 (soma-in-fusion design). Reload the beam-row palette if Soma uses row 2 for souls | `TransferSamusGraphics` 0x0800DF94 runs again from the next frame; reload `gSamusPalette` (suit) |
| 6 | HUD: switch the hijacked HUD to HP/MP and force a full redraw | Switch back to energy/missiles/PB and force a redraw |

**Cost.** Smaller than Aria's, because there is no entity allocation and graphics stream every frame anyway. About
1 frame of work (INFERRED).

**Resident RAM.** About 0x40 B for the Samus stash plus about 0x200 B for Soma's record. The soma-in-fusion review
found no proven-free EWRAM hole for the whole game (its R2, R3). So the swap records must live in the RAM budget that
spike S5 of that study confirms.

### 1.5 What must stay resident for the inactive character (one body)

| Character | Resident while inactive (in either engine) | Size | Not resident |
|---|---|---|---|
| Soma | Aria player block layout: equipment, level, HP/MP current and max, stats, EXP, gold, inventory, soul ownership nibbles and equipped souls, ability bits, button config (`0x0201325C`-`0x020133EB`) | 0x190 B | Weapon and soul entities, his OBJ VRAM, animation state |
| Samus | `gEquipment` (16 B: current and max energy, missiles, PBs, beam/missile/suit/misc bits); selected beam and missile mode; about 8 B of flags | about 0x20 B | `gSamusData`, physics, projectiles, `gPrevious64Positions`, graphics |
| Julius (Aria only) | Today he shares Soma's block. If kept as a third hero, he needs his own copy of the fields his create writes | up to 0x190 B | |

Inside the host engine these records sit in EWRAM. At a crossing they are serialised to the live copy in SRAM, because
a crossing runs `RegisterRamReset` (combined-rom study, and review-samus R3/item 3).

---

## 2. State conversion at a swap and at a crossing

### 2.1 Placement: the safe-placement test

The incoming hero arrives at the outgoing hero's feet: the same x, the same floor y. The coordinate conversions are
those of the port studies: `fusionX = ariaX*4` and `fusionY = (ariaY+1)*4-1` (samus-in-aria, to confirm in its S3).

`fits(hero, pose, x, y)` is true when every sample point of the hero's **terrain box for that pose** is non-solid:
- **Aria:** sample every 8 px on the box edges and inside it with `FUN_08001A00(x, y)`. A cell is solid when shape <
  4 and bit 1 is set, or when the 16 px box bitmap says 3 (breakable walls). For slopes, the point is solid when it
  lies under the `FUN_08001B40` surface.
- **Fusion:** sample every 16 px with `ClipdataProcess(y, x)`, testing `SOLID_FLAG`.

Then:

```
place(hero, x, y):
  for pose in poseLadder[hero]:              # Samus: stand(31 px) → crouch → morph(15 px)
                                             # Soma: stand(32) → crouch(16) → slide-pose / bat if owned
    for dx in 0, -4, +4, -8, +8 (px):        # small nudge, never through a wall: the path from x to x+dx must be clear
      if fits(hero, pose, x+dx, y) and supported_or_was_airborne(hero, x+dx, y): return (pose, x+dx)
  return REFUSE
```

Rules:
- A pose the hero cannot reach without an item is excluded. Morph needs Morph Ball; slide needs the slide ability
  bit 1; bat needs the bat soul.
- The refusal is deterministic, so the randomizer can model it (section 7).
- **Terrain boxes still unmeasured:** Soma's head and foot probes (soma-in-fusion S1) and Samus's per-pose boxes in
  `sSamusCollisionData` 0x0828D794 (VERIFIED as a table, values not extracted). This is spike CS-2.

### 2.2 Conversion table

| State | At an in-place swap (recommended default; modes may override) | At a crossing (same hero continues) | Evidence |
|---|---|---|---|
| Position | Same feet position. Pose from the placement test | Door spawn of the target room (handoff record) | Spike: the position was kept exactly (VERIFIED) |
| Velocity | **Zeroed.** The incoming hero starts at rest; mid-air it falls from the swap point | Zero (door spawn) | Spike: after a swap 8 frames into a jump, vy became 0 and the new hero fell and landed normally, both directions (VERIFIED, `midair.json`) |
| Facing | Kept | Door direction | Spike: +0x58 bit 6 restored (VERIFIED) |
| Morph ball, slide, bat | The incoming hero takes the smallest pose that fits. An outgoing morph becomes Soma crouch or slide (or a refusal) | Native door poses (Fusion tubes take the standing pose) | INFERRED |
| Shinespark charge, speed-boost counter | Cleared | Cleared | Panel rule (gameplay-loops 2.4); INFERRED needed, because Samus's counters live in the discarded runtime state |
| Mid-attack, live weapon or projectile | The attack is cancelled; weapon and soul entities are deleted; Samus beams are cleared | Cleared | Spike: swapping 3 frames into a Julius attack removed all 12 helper and weapon entities with no visual debris (VERIFIED, v1) |
| Health | **Separate pools per hero** (panel recommendation). Soma HP/MP in his record; Samus energy and ammo in hers | Carried in the records | The spike shows Aria's create keeps HP because HP sits in the shared block: Julius inherited Soma's 296 HP (VERIFIED). A separate pool needs per-hero records |
| Resources | Missiles/PBs and MP are not converted. Shared-vitality *max-ups* are a randomizer item rule, not a swap rule | Same | Design |
| Status effects (Aria poison/curse/petrify; Fusion environmental damage) | Cleared on the incoming hero (Aria's create already calls `Reset_Player_Statuses(7)`). The outgoing hero's statuses are dropped | Cleared | VERIFIED call; effect not tested |
| Invulnerability frames | **Incoming hero starts with 0 i-frames** (no grant), as the panel requires | Door spawn i-frames per engine | Spike: swapping on the frame of a zombie hit (Soma 320 → 308, state 0x0C) gave Julius state 0 for 1 frame, then a **second hit** (308 → 296) and state 0x0C. A swap cancels knockback and i-frames (VERIFIED, `special.json` d) |
| Hurt or knockback state | Cancelled (see above). Modes that want "no swap while hurt" use the refusal predicate | | VERIFIED |
| Double jump, Hippogryph and other per-airtime counters | **Reset by the new entity** (all counters live in the zeroed slot or are re-initialised) | | INFERRED; this is the chaining exploit of section 7 |

### 2.3 Special forms and transitions in progress

| Situation | Swap behaviour |
|---|---|
| Area-name banner, dialogue, menus, map | Aria pauses entity updates. The spike's HUD hook did not run for 117 frames during the "Castle Corridor" banner (VERIFIED). Production: queue the request and fire on the first frame with MenuState == 1 |
| Door or room transition (Aria MenuState 3 / 8; Fusion door fade) | Deferred to after the load |
| Fusion elevator ride, save/nav/recharge/security pad, data download | Refused (scripted pose; Soma delegates these to Samus code) |
| Ladder or monkey bar (Samus), ledge hang | Refused (no Soma equivalent) |
| Soma in Hippogryph state 5, dive kick 7, rush 9, stone 0xF, teleport 0x11 (Soma state switch `0x0801BA50`) | Deferred to state 0, 2 or 3; never mid-move |
| Samus shinesparking, screw-attack spin, wall-jump frame | Deferred until grounded (default) |

### 2.4 Predicates for refusing or deferring a swap

One table, evaluated by both engines. A mode or preset enables rows, so no rule is baked in.

| Predicate | Kind | Default | Source |
|---|---|---|---|
| `engine_busy` (not MenuState 1 / not `SUB_GAME_MODE_PLAYING`, transition, banner, dialogue, pause) | defer | on | engine state |
| `scripted_pose` (pads, elevator, download, Core-X absorb, Soma states 5/7/9/0xF/0x11, Aria cutscene lock bits `0x020131B8`) | refuse | on | engine state |
| `no_fit` (placement test fails) | refuse | on | section 2.1 |
| `airborne` | defer until grounded or swimming | on in logic presets; off in "chaos" | gameplay-loops 2.4 |
| `hurt` (knockback state, Aria 0x0C/0x0D) | defer | off (allowed, panel tactic) | mode |
| `cooldown` (frames since the last swap < N) | defer | N = 60 | mode (visible swap pip) |
| `incoming_dead` (HP 0, two-body or team modes) | refuse | on | mode |
| `incoming_not_allowed_here` (stage capability, "hero not yet ported into this engine") | refuse | on | build stage |
| `room.noSwap` | refuse | per room | room flag table |
| `room.nativeOnly` (arena: only the native hero) | refuse; on entry, auto-swap to the native hero | per room | room flag table |
| `room.autoSwapTo(hero)` (Home Finales doors) | forced swap on entry | per room | mode |
| `global.escape` (Fusion escape timer, Aria Chaotic Realm) | refuse | on | event flags |

**Per-room flag table** (randomizer-generated, one byte per room per engine, in ROM):
- `noSwap`;
- `nativeOnly`;
- `autoSwapTo`;
- `deferUntilEvent`, for rooms where a cutscene event entity is alive.

Candidates for `nativeOnly`:
- Fusion: Zazabi-X, B.O.X. 1-2, Nightmare-X, the Core-X rooms, the SA-X encounter rooms, Omega and the escape.
- Aria: Graham, Julius and Chaos rooms (Home Finales), Chaotic Realm.

From gameplay-loops 2.3.

### 2.5 Special objects that assume a particular character

| Engine | Object | Assumption | Swap consequence | Handling |
|---|---|---|---|---|
| Aria | Cutscene events (object 0x20; `CreateCutsceneEvent` reads JuliusMode at `0x0805B462`) | The story branch is chosen **when the event entity is created** (room load) | A hero swapped in after the load meets the other hero's branch. The spike's Julius triggered Mina's Soma dialogue (INFERRED; Julius walks faster and reached the trigger) | `deferUntilEvent`, or re-create events after a swap |
| Aria | Pickups (`Load_Entity` deletes them in Julius mode, `0x0800F348/F3D4/F43C`) | Decided at spawn | Pickups created as Soma stay after a swap to a no-pickup hero, and the reverse (INFERRED) | Traits byte read at collect time |
| Aria | Candles (`CommonBreakableUpdate` `0x08045FD4/6016`) | Hearts in Julius mode | Read live, so it follows the swap (INFERRED) | Traits byte |
| Aria | Boss orb (`Create_BossOrb` `0x080D6F18`), soul drop (`0x080D7336`), soul statues | Soma claims souls | An orb spawned while Samus is active must linger (panel identity rule) | Orb waits for Soma |
| Aria | Graham (`== 1` sites `0x080D2482`, `0x080D2D16`, `0x080D2E3C`) | Soma path | Home Finales `nativeOnly` | Room flag |
| Aria | Killer Doll, Nemesis (rewrite `0x02013168`) | The player pointer stays put | A swap re-stores `0x02013168` = slot 0 and can cancel the decoy (INFERRED) | Refuse while a decoy is active, or keep the pointer |
| Aria | Hammer's shop, save statue (0x1C), warp (0x1F) | Soma's stats and menus | Read the active hero (ASSUMED) | Traits |
| Aria | Init_Player_Stats readers `0x08033DB2`, `0x08033E76` (review-samus R1) | Mode-dependent stats | A create can rewrite stats (INFERRED) | Per-hero record restore (as v1) |
| Fusion | Save, navigation, recharge, security and data pads; elevators | Samus poses | Soma delegates to Samus code (soma-in-fusion). A swap is refused while a pad runs | `scripted_pose` |
| Fusion | Core-X absorption, X parasites | Samus absorbs | Core-X lingers for Samus (panel rule) | |
| Fusion | Yakuza, Zazabi, Nightmare gravity, SA-X, Omega (1-energy and Ice Beam script) | Samus states | `nativeOnly` | Room flag |
| Fusion | MARS escape, Navigation lockout | | `global.escape` | |

---

## 3. Menus and HUD for the visiting hero

| Option | What it is | Cost | Fit |
|---|---|---|---|
| **A. Quick-menu in the host engine** | A one-screen overlay drawn on BG0 in the host. For Soma on the station: equipped red/blue/yellow soul and weapon, cycled with the d-pad. For Samus in the castle: a read-only status (energy, tanks, missiles, PBs, beam list, suits) plus beam toggles | 2-3 agent-weeks per engine (text, cursor, BG0 save/restore, input lock). Data comes from the hero's record | Best UX. Works anywhere |
| **B. Hop to the home engine's own pause menu** | Open Aria's real equip/soul menu by crossing into the Aria engine "in place" (save state, warm switch, open the menu, switch back) | Reuses the crossing; menus are free. **About 2 × 0.4-0.9 s of fades** per visit (combined-rom estimate, unmeasured), and the host room must be reloaded exactly, including enemy state, which the crossing does not preserve | Cheap to build, but it resets the room (enemies respawn) and feels like a reboot. Contradicts "no visible game switch" in spirit |
| **C. Restrict loadout changes to places** | Edit loadouts only in save rooms of the home world, or at a "loadout terminal" object placed in each world | Lowest code (only a read-only HUD in the host) | Conflicts with free play in long visits; acceptable as a mode |
| **D. Minimal in-HUD cycling** (soma-in-fusion's "SELECT cycles red soul, L+SELECT blue") | No screen: chords cycle the equipped soul | Under 1 agent-week | Collides with the swap input (section 6); keep as a host-menu shortcut only |

**Recommendation:** A, with C's save-room access to the full home menu as the stage-1 fallback.
- Soma-on-station HUD: HP/MP digits plus a red-soul icon (soma-in-fusion S8).
- Samus-in-castle HUD: energy, tanks, missiles and PBs, drawn through the traits byte (samus-in-aria 3.8).
- Both HUDs are re-created by the swap service, step (e).
- A pause-menu entry "Swap hero" lives in both engines' pause screens (section 6).

---

## 4. Inventory and save model

| Data | Owner | Where at runtime | Where in SRAM | Read by the other engine? |
|---|---|---|---|---|
| Soma record (Aria player block layout 0x190 B, incl. souls, equipment, level/EXP, HP/MP, gold) | Soma | Aria: `0x0201325C` (native). Fusion: a Soma block in Fusion EWRAM (budget from soma-in-fusion S5) | Aria live struct (combined-rom 5.2, "character state lives in its home game's struct") | Yes: Fusion's Soma code reads and writes the same layout |
| Samus record (`gEquipment` 16 B + selection + flags) | Samus | Fusion: `0x03001310` (native). Aria: the Samus state block | Fusion live struct | Yes: Aria's Samus code reads the same layout |
| Julius record (if kept) | Julius | His own copy (the spike proved his create corrupts a shared block) | Aria spare slot | n/a |
| Active hero, active world, swap mode, swap cooldown | shared | shared block in each engine's RAM | shared block (0x100 B) | both |
| Park records (two-body): {world, area, room, door or x/y, facing, pose, HP>0} × 2 | shared | shared block | shared block | both |
| Team items, location bits, boss bits, Seals/Metroids, randomizer progression | shared | shared block | shared block | both |
| Room-local state across a swap (blocks broken, enemies killed) | engine | engine RAM, unchanged by a swap | none | n/a (a swap does not reload the room) |

**What each event writes:**

| Event | Writes |
|---|---|
| In-place swap | The outgoing hero's record (RAM); shared `activeHero`; cooldown. No SRAM write (cheap, can be spammed) |
| Crossing | Both heroes' records and the shared block to the SRAM live copy, then the handoff record (combined-rom 5) |
| Save room | Committed copy of everything |
| Two-body swap to the partner in the other engine | The same as a crossing, plus the outgoing hero's park record |

A single address per record, valid in whichever engine is running, also serves autotrackers (gameplay-loops 6,
item 5).

---

## 5. The two-body variant

| Need | One body | Two bodies adds |
|---|---|---|
| Hero records | yes | the same |
| Park record per hero | no | about 16 B each: {world, area/sector, room, x, y, facing, pose, alive} |
| Swap to the partner in the same room | in-place swap | the same service, but placement = park position, not current feet. The outgoing hero is **not** shown (only one body is drawn) unless "Regroup" is on |
| Swap to the partner in another room, same engine | n/a | an in-engine teleport to the park room (Aria: `TeleportPlayer` `0x08011F44` / MenuState 8 substate 0, measured about 10 frames, combined-rom; Fusion: door warp to room plus x/y, ASSUMED via MARS start-location code), then create at the park position |
| Swap to the partner in the other engine | n/a | the crossing handoff with `target = park record` and `activeHero = partner`. The receiving init hook spawns at x/y instead of a door (the combined-rom handoff already carries x, y and character) |
| Parked hero shown in the world | no | optional (portrait dot on the map, gameplay-loops 3). A visible parked sprite needs an NPC entity and is not recommended |
| Death or HP 0 of the parked hero | n/a | `incoming_dead` refusal |
| Safety of the park spot | n/a | Park only where the placement test passes and the room is not `noSwap`. For a door-anchored park ("resume at the last door", finalist 3), placement is always valid |

**Cost of supporting both:** about 1-2 agent-weeks over one-body (INFERRED). The in-place service, refusal table and
records are shared. The only new pieces are the park record, a teleport-then-create path per engine, and a
"spawn at x/y" branch in the crossing's arrival hook.

The door-anchored park ("the partner resumes at the entrance of the last door they used") is cheaper and safer than
an exact-x/y park:
- every engine already spawns at doors;
- the room state is reloaded anyway.

Recommend the door anchor for stage 1, as the panel's finalist 3 does.

---

## 6. Input

### 6.1 Audit

| Button / chord | Aria, Soma (vanilla) | Aria, Julius | Fusion, Samus (vanilla + MARS) | Fusion, Soma (planned) | Community / tools |
|---|---|---|---|---|---|
| A | jump (configurable, `0x02013398`) | jump | jump, spin, wall jump (mf `samus.c`) | jump | |
| B | attack (configurable) | whip | fire, charge, bombs | attack | |
| L | backdash / ability (configurable; backdash needs bit 0) | backdash (ASSUMED) | diagonal aim (`gButtonAssignments.diagonalAim`) | backdash | |
| R | guardian soul (configurable) | ASSUMED special | arm missiles / PBs (`armMissiles`) | guardian | |
| START | pause menu | pause | pause (`gButtonAssignments.pause`, mf `in_game.c`) | pause | |
| SELECT | **map** (VERIFIED: SELECT, L+SELECT, R+SELECT and L+R+SELECT all open MenuState 4, the map, in vanilla) | map (ASSUMED) | **unused in play** (only in the debug free-move mode, mf `in_game.c`; ASSUMED none in the rest of `samus.c`) | (soma-in-fusion proposed SELECT / L+SELECT for soul cycling) | |
| Up+B / Down+A | bullet soul / slide | subweapon / slide (ASSUMED) | aim up / crouch | same as Aria | |
| L+R | nothing in vanilla (VERIFIED: no menu change) | | **Held at boot: Fusion's "erase all saved data?" menu** (review-combined-rom R4, VERIFIED there). A crossing boots Fusion, so L+R held through a crossing would open it unless patched | | diamondsoul's boss gym uses the L+R chord (debug builds) |
| L+SELECT | map | | | | **aos_rando `telestart`: return to the start room** (report 04) |
| A+B+START+SELECT | soft reset (ASSUMED) | | soft reset (`SoftresetCheck`, report 01) | | |
| Pause menu L | | | MARS / Randovania: Warp to Start (report 02) | | |

### 6.2 Proposal

**Swap = hold SELECT, press R.** Aria's map moves to "SELECT released with no other button pressed while it was held".
- Collides with nothing in Fusion: SELECT is unused, and R alone arms missiles, which is harmless and cancelled.
- In Aria, R would trigger the guardian toggle. The swap handler consumes the R press, as the spike consumed SELECT
  (VERIFIED: the hook cleared SELECT in the pressed word `0x02000016`, and the map did not open).
- Keeps L+SELECT free for the community's telestart convention.
- Avoids L+R, which is dangerous near Fusion's boot (R4).
- Avoids A+B+START+SELECT.
- Cost to Aria: the map opens on release instead of on press, which is 1+ frames later and only noticeable as
  latency.

**Hook ordering.** The handler must run **before** `GameState_InGame_Update` reads SELECT. The spike's HUD hook
consumed SELECT in time, which shows that this ordering holds at least for the HUD slot (VERIFIED). A production hook
belongs in the main loop after `UpdateInput`.

**Fallback.** A "Swap" entry in both pause menus (Aria pause and Fusion's status screen). It goes through the same
request queue, so the refusal rules apply.

**Option.** A remappable swap button in the shared block. Players who use Aria button configs that put guardian on L
can choose SELECT+L instead, giving up telestart.

---

## 7. Consequences for randomizer logic

**Model.** For each game, one graph with per-(hero, world) capability tables (randomizer-core).
- **One body, free swap:** the state is (region, set of heroes available in this engine). At nodes tagged
  `swapSafe`, the capability set is the **union** of both heroes' capabilities. Elsewhere it is the current hero's.
- A node is `swapSafe` when it is a standing spot where both heroes pass the placement test and the room has no
  `noSwap`/`nativeOnly` flag. Generate it per room from collision data with the same `fits()` code, run offline.
- **Edges inside a `nativeOnly` room** use only the native hero.
- **Two-body:** the state adds both park locations. Use the panel's restriction ("the parked partner moves only when
  played") so that search stays a product of two single-agent searches with rendezvous at crossings. INFERRED
  tractable (randomizer-core E3 showed 12 states for 2 heroes × 6 regions).

**Exploits and the rules that close them:**

| Exploit | Mechanism (evidence) | Closing rule |
|---|---|---|
| Air-jump chaining (Malphas, swap, Space Jump/Hi-Jump, swap, Malphas...) | A swap creates a fresh entity, so per-airtime counters reset. The spike showed the mid-air swap itself works and keeps the height (VERIFIED). The counter reset is INFERRED | `airborne` → defer until grounded (default); logic never uses mid-air swaps |
| Momentum carry (shinespark or speed-booster speed into Soma; Hippogryph into Samus) | Velocity is zeroed by the create (VERIFIED) | Already closed by "zero velocity". Keep it a rule, not an accident of the create |
| Damage cancel or i-frame refresh | A swap cancels knockback state 0x0C (VERIFIED). The incoming hero has no i-frames; it took an immediate second hit in the test (VERIFIED) | No i-frame grant (panel). `cooldown` 60 frames. Separate pools make swapping out at low HP a tactic, not a heal |
| Animation cancel (swap out of a long recovery: hard landing, attack recovery) | The attack was cancelled in the test (VERIFIED) | Accept it (deterministic, visible) or defer during states 1 and 4 |
| Clipping into walls by swapping into a bigger body | Placement test plus nudge never moves through solids | `no_fit` refuse |
| Swap in a cutscene trigger to get the other hero's branch (Graham, Mina events) | Events pick the branch at creation (INFERRED from the spike) | `deferUntilEvent` and `nativeOnly` rooms |
| Out-of-logic double use of pickups that differ by hero (Julius-mode pickup deletion) | Decided at spawn | Read the traits at collect time |
| Free healing via the other pool in a race | Separate pools | Mode setting (shared pool option for casual) |

---

## 8. Spike: in-place Soma ↔ Julius swap in Aria (run)

**Build.**
- `tools/spikes/character-swap/swap-hook.asm`: armips, 2 variants. It patches the HUD update pointer literal
  `0x08043104` to `SwapHook` at `0x08700000` and uses debug RAM `0x0203F800-0x0203FA8F`.
- Triggers:
  - a RAM mailbox `0x0203F810`;
  - the chord L+R held, then SELECT pressed.
- Built in `build/character-swap/` as `aria-swap-v0.gba` (bare: delete, flip, Init_Player_Entity, restore position
  and facing) and `aria-swap-v1.gba` (v0 plus the purge of slots 0x01-0x11 and save and restore of the 0x190-byte
  player block).

**Drive.**
- `swap_run.py`: 3 rooms (start room `0x0850EF9C` → Castle Corridor `0x0850F15C` → back), 23 checkpoints with a
  screenshot each.
- `special_states.py`: mid-attack, 20 rapid swaps, swap on a hit.
- `midair.py`: swap 8 frames into a jump, both directions.

Montages: `build/character-swap/v0/montage.png`, `build/character-swap/v1/montage.png`.

**Results:**

| Area | v0 (bare) | v1 (purge + record restore) |
|---|---|---|
| Crash, hang, watchdog | none (runner `result: ok`; the memory-error log classes and counts match a vanilla run of the same length) | none |
| Lag frames around swaps | 0 (10 hook frames in each 10-frame window) | 0 |
| CPU per swap | 36-53 scanlines | same |
| Sprite in place, correct palette | yes, all rooms | yes |
| Camera | continuous | continuous |
| HUD | re-created. Julius's cross icon **stayed after swapping back** (leaked slot 0x11) | icon removed when back to Soma. Julius shows a subweapon icon read from Soma's block (because the block is shared) |
| Entity slots | **leak**: after N Julius round trips, 2N entities (0x0803579D, 0x080353C1) remain in 0x02-0x10, plus 0x080344F1 in 0x11 | clean: only slot 0 and the HUD after any number of swaps (20 rapid swaps verified) |
| Player block | **corrupted**: `0x02013268` 0→50, `0x02013269` 1→0, `0x0201326C` 0→255, `0x02013396` 0→0x20, persisting after swapping back | identical to the start after every swap back |
| OBJ VRAM slot table `0x02012FF0` | **leak**: slots A-D allocated by the first Julius create, never freed, survive 2 room loads | **same leak** (not fixed) |
| OBJ palette rows 2-3 | overwritten with Julius colours and kept after swapping back (harmless in these rooms; conflicts with Samus's planned rows) | same |
| Swap during attack | weapon entity left over | all weapon and helper entities gone |
| Swap mid-air | velocity zeroed, the new hero falls from the swap point and lands (both directions) | same |
| Swap during a hit | knockback cancelled, i-frames lost, second hit taken at once | same |
| Door crossing as the swapped-in Julius | room load fine, Julius arrives (`r3-0`) | same |
| Chord L+R → SELECT | swaps; map does **not** open (SELECT consumed) | same |
| Swap during the area banner | not possible: the HUD hook is paused (117 frames waited) | same |

**Still broken, and what is needed:**
1. The VRAM slot leak. Record the handles that `0x0803AFB8` and `0x0803B800` return during each hero's create (wrap
   both while a create runs) and free them with `0x0803B980` on swap-out. About 1-2 days.
2. Palette-row restore for borrowed rows.
3. A per-hero record for Julius instead of the shared block.
4. A main-loop hook and request queue instead of the HUD entity.
5. Cutscene-event re-evaluation.

Not tested:
- Soma with souls equipped (familiars, active blue souls). The start file has none.
- Status effects, sound, boss rooms, saving after a swap, and a save statue.

---

## Experiments run

| # | What | Command or script | Result |
|---|---|---|---|
| E1 | Disassembly of the bring-up path | `node DS/tools/re/diamond/rom-query.mjs --rom <aria> dis 0x0801487C 0x1A0`; `fn 0x08014628`; `dis 0x08014720 0x140`; `fn 0x0800C5D8`, `0x08000DA0`, `0x08000E14`, `0x0802DFF0`, `0x080235C8`, `0x080354C8`, `0x080355D0`, `0x0803B980`; `dis 0x0804306C 0xA0` | Table 1.1. Creates assume a new game; Clear_Blue acts only in Soma mode; GetEntitySlot needs a free slot 0; CreatePlayerHPDisplay allocates a new HUD |
| E2 | Key layout and vanilla chords | `python3 -I tools/spikes/character-swap/probe_keys.py` → `build/character-swap/probe_keys.json` (3 s) | Held word `0x02000014` uses KEYINPUT bits (L 0x200, R 0x100, SELECT 4). SELECT, L+SELECT, R+SELECT and L+R+SELECT open the map (MenuState 4); L+R does nothing. Facing = +0x58 bit 6 |
| E3 | Build test ROMs | cwd `build/character-swap`: `armips ../../tools/spikes/character-swap/swap-hook.asm -strequ OUTROM aria-swap-v<N>.gba -equ VARIANT <N> -sym swap-v<N>.sym` | 2 ROMs, 226 bytes changed in v0 |
| E4 | Swap tour, 3 rooms | `python3 -I tools/spikes/character-swap/swap_run.py build/character-swap/aria-swap-v<N>.gba v<N>` (3.7 s each) → `v<N>/log.json`, PNGs, `montage.py` | Section 8 table |
| E5 | Awkward states | `python3 -I tools/spikes/character-swap/special_states.py build/character-swap/aria-swap-v1.gba v1-special` (3.5 s) → `special.json` | Attack cancel clean; 20 swaps, no leak (entities, block); hit swap gives a second hit |
| E6 | Mid-air | `python3 -I tools/spikes/character-swap/midair.py build/character-swap/aria-swap-v1.gba v1-special` → `midair.json` | vy zeroed, falls and lands, both directions |
| E7 | Vanilla control runs | inline in `tools/spikes/character-swap/` (walk-left screenshot; vanilla vs v1 runner logs over 5,119 frames) | HUD present in vanilla at that spot; identical error-log classes and counts in vanilla and v1 |
| E8 | Source reads | mf `src/samus.c` (0-100k characters), `src/in_game.c` | Button use in section 6 |

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Swap by calling the stock `Init_Player_Entity` only (v0) | Leaks entities, corrupts the shared block, and leaks VRAM (VERIFIED) |
| Keep both heroes' entities alive and toggle visibility (Aria) | Two slot-0 players break `0x02013110/0x02013168` targeting, double VRAM (Soma F+E plus Samus B+F+A+E = 6 of 16 slots), and the hidden hero still runs collision. No gain over a 1-frame re-create |
| Swap only through a crossing-style warm reboot, even within one world | 0.4-0.9 s and a room reload per swap; loses room state. Kept only for menu option B and the two-body cross-engine swap |
| Swap only at save rooms or doors | Contradicts the lead ("any moment and place"). It remains as a mode through the predicate table |
| HUD-entity hook as the production trigger | Paused during banners and dialogue (VERIFIED). A main-loop hook with a queue is needed |
| L+R chord as the swap input | L and R presses trigger backdash and guardian in Aria; L+R held at Fusion boot opens the erase menu (review-combined-rom R4); it collides with the DS gym |
| SELECT alone as the swap input | Aria's map; soma-in-fusion's soul cycling |
| Shared HP pool (what Aria does by accident today) | The panel prefers separate pools. It is offered as an option |

---

## Spikes, in order (riskiest first)

| # | Name | Goal | Success criterion | Effort |
|---|---|---|---|---|
| CS-1 | Aria resource ownership | Wrap `0x0803B800`, `0x0803AFB8`, the palette loader `0x0803C7B4` and `GetEntitySlot` while a create runs, and record every handle, row and slot per hero; free them on swap-out | After 50 swaps the slot table `0x02012FF0`, palette rows 2-5 and entity slots equal the pre-swap state; then a room with a big enemy set loads normally | 2-3 days |
| CS-2 | Terrain boxes and `fits()` | Measure Soma's probe offsets (soma-in-fusion S1) and extract Samus's per-pose boxes from `sSamusCollisionData`; implement `fits()` for both engines offline in Python on room collision | Per-room `swapSafe` census for Aria (all 343 rooms) and a Fusion sample. List of refusals in tunnels and low corridors | 3-5 days |
| CS-3 | Main-loop swap queue | Move the trigger to a main-loop hook after input. SELECT+R with map-on-release. Queue with the deferral predicates | Swap requested during the banner, dialogue, pause and transition fires on the first legal frame; the map still opens on SELECT tap | 2-3 days |
| CS-4 | Fusion stash swap (after the soma-in-fusion S2 proxy exists) | Flip between Samus and the proxy box hero mid-room, with stash and restore of `gSamusData`/`gEquipment`, projectile clear, palette reload, HUD redraw | 50 swaps in 3 rooms, including morph-tunnel refusal and mid-air; Samus resumes with the identical `gEquipment`; no stray projectile | 3-5 days |
| CS-5 | Aria third character slot | 3-entry tables (samus-in-aria) plus a dummy Samus create with an owned-resource list, swapped like CS-1 | Soma ↔ dummy ↔ Julius in any order, no leak | 2-3 days |
| CS-6 | Record serialisation at a crossing | Write both hero records and the active hero through the handoff (combined-rom S3) | Cross as the visiting hero and back; records byte-identical | 2-3 days |
| CS-7 | Event and object audit | For each `JuliusMode`/traits reader and cutscene event: is it decided at creation or read live? | Table of objects needing `deferUntilEvent` or a live read | 1 week |
| CS-8 | Two-body park | Door-anchored park records; swap to the partner in another room (teleport) and another engine (handoff) | Partner resumes at the recorded door, in both engines | 1 week |
| CS-9 | Quick-menus | Soma loadout overlay in Fusion; Samus status overlay in Aria | Equip a red soul on the station; read Samus's status in the castle | 2-3 weeks per engine |

---

## Decisions needed from the lead

| # | Question | Options | Recommendation |
|---|---|---|---|
| D1 | Default deferral when airborne | defer until grounded / allow mid-air | Defer in all logic presets; allow in a "chaos" option (no logic credit) |
| D2 | Health pools | separate / shared | Separate (panel); shared as a casual option |
| D3 | Swap input | SELECT+R (map on SELECT release) / SELECT+L / pause-menu only | SELECT+R plus a pause entry; remappable |
| D4 | Visiting hero's loadout menu | host quick-menu / hop to home menu / save rooms only | Host quick-menu; save-room access to the full home menu at stage 1 |
| D5 | Swap cost | none / visible ~20-frame swirl plus 1 s pip / resource cost | Swirl plus pip (panel); the engine itself needs 1 frame |
| D6 | Keep Julius as a third hero in a combined game | keep (own record) / drop from the combined game | Keep for the community, as mode 1 with his own record; never swappable mid-game unless chosen |
| D7 | Two-body park anchor | last door / exact x/y | Last door |
| D8 | Swapping during cutscene-triggering rooms | defer until the event ends / refuse in the whole room | Defer per event |

---

## Not checked

- **Fusion side:** nothing ran (no Soma-in-Fusion exists). Section 1.4 is a design from the soma-in-fusion and mf
  sources.
- **Freeing the VRAM slots:** the handle and free path (`0x0803B980`) are inferred from Clear_Blue, not tested.
- Swaps with **souls equipped**, familiars, Soma's ability souls (double-jump counter reset is INFERRED), status
  effects, sound, boss rooms, saving or loading after a swap.
- What `Init_Player_Entity`'s global writes (`0x02013214`-`0x0201321C`, `0x020131B4`, `0x020004BE`) mean, beyond
  being harmless in these rooms.
- Whether the Mina dialogue in the spike was triggered by Julius's walk speed (INFERRED) or by the swap.
- Julius's L/R and subweapon inputs; Aria's soft-reset combination; Fusion's use of SELECT past the first 100k
  characters of `samus.c` and in the pause screen.
- Terrain boxes of both heroes, so the placement test is specified but not calibrated.
- CPU cost of a Samus or Soma create in a foreign engine (only Soma and Julius creates were measured).
- The two-body and crossing costs. They rely on combined-rom's unmeasured 0.4-0.9 s switch estimate.
