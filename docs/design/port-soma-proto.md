# Port prototype: the first Soma in Fusion (SP-07)

Date: 2026-11-11 (one-hour push). Prototype only: a test unit that no default image includes.
Tags: **VERIFIED** (run or read in this session, method given), **INFERRED**, **ASSUMED**. Everything ran in mGBA
0.10.5 (HLE BIOS) through `tools/sram_trace.py`. Nothing ran on hardware.

Inputs: `feasibility-soma-in-fusion.md` and `review-soma-in-fusion.md` (the review wins), architecture AD-15, 3.4, 5.2,
`ref/mf` (`src/samus.c`, `src/data/samus_data.c`, `src/sprite_util.c`, `src/clipdata.c`, `src/bg_clip.c`,
`src/projectile.c`, `include/structs/*.h`, `linker.ld`).

| Piece | Where |
|---|---|
| Test unit | `src/kernel/testhooks/soma-proto/` (`soma.c`, `patches.json`, `symbols.txt`, `unit.json`) |
| Driver | `tools/spikes/soma-proto/run.py` |
| Output | `build/soma-proto/` (per-frame JSON logs and screenshots, git-ignored) |

## Result: which rung holds

All five rungs hold, in the limited sense stated in each row. Samus's own sprite still draws (standing or mid-air
animation). That is expected: graphics belong to another task.

| Rung | Status | Evidence (all VERIFIED by `run.py` sessions, logs in `build/soma-proto/`) |
|---|---|---|
| 1. Soma's routine replaces Samus's update, switchable | **Holds** | Flag byte `0x03006000` = 1: walk is exactly 6 sub-px/f (1.5 px/f). The camera follows: screenshots show the view scrolling with him, and doors load the next room. Flag = 0 (`samus` script, same image): Samus walks, runs and jumps as vanilla (x 1888→596, jump apex 432) |
| 2. Floors, walls, jumps, landings, 600 frames, two rooms | **Holds, ceiling not tested** | `walk` (Docking Hall, room 3 → 0 → 3, 600 frames). `wall` (room 3 → 6): he climbs the hall's staircase slope (y 703→575), goes through the door and stops at a wall in room 6 (x 344, LEFT held 55 frames). Jump: rise **207 sub-px = 51.75 px**, apex 20 frames after take-off, landing 42 frames after take-off. Aria's measured value is 51.77 px (study and review). He rides the save pad (a solid sprite) and walks off it. A ceiling hit was never provoked, so the ceiling code path is untested |
| 3. Door or hatch transition | **Holds** | Open doors both ways (rooms 3↔0, 3→6, 19→21). Closed blue hatch, Sector 1 save room 19: without a swing (`hatchctl`) he is stopped at x 280 against the hatch for 300 frames. With one swing (`hatchback`) the hatch opens (counter +1), he walks through it and arrives in room 21 |
| 4. Enemy damage, knockback, invincibility | **Holds** | A Zebesian (sprite id 115) was moved onto him by the test (`spr` step, see Method). Energy 99→5, the hurt request reached our hook, he was knocked 24 px away from the sprite in an arc, and invincibility counted 60→0. While it was above 0 there was no further damage. The second contact (5→0) handed the body back to Samus's code, and Fusion's own death pose (62) ran. Control with the flag off: vanilla Samus takes the same 94 damage, with 48 i-frames |
| 5. First attack | **Holds** | B starts a 16-frame swing. On its 4th frame a 24×20 px box in front of him at chest height is tested against every live sprite and passed to Fusion's own `ProjecileDealDamage(slot, 2)` (mf's spelling, vanilla `0x080835F8`): Zebesian health 90→88→86. With health forced to 2, one more swing killed it. Fusion's death ran: the sprite flashed, its pose went to 88, and an X parasite (id 56) spawned in the slot |

## How it works

Fusion calls each step of Samus's frame through a one-entry function-pointer table (mf `src/data/samus_data.c`,
vanilla `0x0828FD00`-`0x0828FD18`; read from the ROM, VERIFIED). The test unit repoints five words. Each is a `word`
patch with a SHA-1 guard, limited to `bases: ["vanilla"]`. Every hook first checks the flag. When it is clear, the hook
tail-calls the vanilla routine, so Samus is unchanged.

| Word | Vanilla | With the flag set |
|---|---|---|
| `+0x00` | `SamusUpdate` `0x080063F8` | `soma_update`: input, walk, jump, gravity, collision, knockback, swing. Writes `xPosition`, `yPosition`, `xVelocity`, `yVelocity` (Samus's units, up positive), `direction`, `pose` (0 standing or 4 mid-air) and `standingStatus`. Returns `SPOSE_NONE` (0xFF) |
| `+0x04` | `SamusSetPose` `0x08008FA0` | `soma_set_pose`: a hurt or knockback request (0xFA, 0xF9) becomes Soma's knockback and i-frames. At energy 0 it clears the flag and passes the request on, so Fusion's death runs. Other requests are recorded at `+0x18` and dropped |
| `+0x08` | `SamusUpdateVelocityPosition` | skipped (Soma moves himself) |
| `+0x0C` | `SamusCheckCollisions` | skipped (Soma resolves his own collision) |
| `+0x18` | `SamusUpdateDrawDistanceAndStandingStatus` | Soma's 12×28 px box written to `drawDistance*`. `STANDING_ENEMY` is kept, as Fusion's own routine keeps it |

`SamusUpdatePhysics` itself still runs. It sets `gPreviousX/YPosition`, the water/slowed physics and the
animation counter, then calls our word.

Collision uses Fusion's own `ClipdataProcessForSamus(y, x)` (`0x08068B1C`, bit 24 = solid). On a box of Soma's size
it makes these probes:
- three columns along the feet and along the head;
- three heights on the leading side, starting 8 px above the feet on the ground, so slopes and low steps are climbed;
- on landing, a lift to the surface (slope tiles report solidity per sub-pixel);
- an 8 px snap down to follow a slope or step while walking.

Hatches use Fusion's `BgClipCheckProjectileHitHatch(xBlock, yBlock)` (`0x0806CB44`), called for the block columns
the swing covers. That is the same test a beam makes. Lock levels are respected: a hatch above the current security
level stays shut. **This is a prototype choice: the lead has not decided how Soma opens hatches.**

Constants: walk 1.5 px/f, jump `-0x4F400` and gravity `0x3A00` (16.16 px) are the review-confirmed Aria values. They
are kept in sub-pixel << 8, which is Aria's 16.16 value >> 6. The following are **ASSUMED** (not measured in Aria):
- terminal fall 6 px/f;
- jump cut on release to −1 px/f;
- knockback −1.5/−2.0 px/f for 16 frames (the study's figure);
- 60 i-frames;
- swing timing (16 frames, hit on the 4th) and reach 24 px;
- 8 px step height.

State lives at IWRAM `0x03006000`-`0x03006021` (struct `SomaState` in `soma.c`). **ASSUMED free in vanilla Fusion.**
The study's canary over `0x03005630`-`0x03007BFF` stayed intact in one session. MARS declares this range as its
free pool, which is why the patches are vanilla-only.

## Method and its limits

- Images: `run.py build` with `SOMA_ARRIVAL=<arrival>` runs `build_combined.py --test-hooks soma-proto
  --cold-boot-arrival fusion:<arrival>` (default save layer). Arrivals used: `md-docking-hall` (Main Deck room 3)
  and `s1-save-room` (Sector 1 room 19). The flag is written after the room is entered; `SOMA_OFF=1` leaves it clear.
- Rungs 4 and 5 used test steps that move the sprite: `spr N dx` writes sprite slot N's x and y next to the hero. The
  hero cannot reach a Zebesian on foot in room 21 because it is one floor up. Contact, damage, knockback and the swing
  then ran through the game's own code. Moving the hero to the sprite (`tp`/`tps`) did not work: the camera did not
  follow a 480 px jump, the sprite stayed off-screen, and Fusion tests contact only for on-screen sprites. The same
  was true with the flag off.
- Energy is Fusion's `gEquipment.currentEnergy`. Soma's own HP, DEF and damage scaling are not built (study D5).
- A save-pad attempt (`savepad` script) was inconclusive with the flag set and with it clear: neither hero stopped
  on the pad, so no save was triggered either way. The save-station question below is still open.
- One bug found and fixed on the way: Fusion's request poses are explicit values (`SPOSE_NONE` = 0xFF, hurt = 0xFA),
  not the next enum numbers. A first build returned 0x4A every frame, which our pose hook swallowed. Kept here as a
  warning for anyone hooking `SamusSetPose`.
- No `make test` was run: this task adds no emulator check and changes no default image. Other agents share
  `src/fusion/patches.json` and the default units, and nothing there was touched.

## What the rest of Fusion reads from Samus, which Soma must keep truthful

Read in mf source this session (VERIFIED reading) unless tagged otherwise.

| Field | Reader | Soma prototype |
|---|---|---|
| `xPosition`, `yPosition` (sub-px, feet centre) | camera scroll, door and transition checks (outside Samus's update, review C6), sprite AI, contact | written every frame; VERIFIED that the camera and doors follow |
| `gPreviousXPosition/YPosition` | contact side (`collisionCenterX >= previousX`), collision data | still set by `SamusUpdatePhysics` |
| `drawDistanceLeft/Top/Right/Bottom` | `SpriteUtilSamusAndSpriteCollision` (Samus's hit box), solid-sprite placement | Soma's box; VERIFIED contact works |
| `standingStatus` | solid sprites set `STANDING_ENEMY` and move `yPosition` to their top; projectile kills clear it | honoured; VERIFIED on the save pad |
| `direction` | contact code sets it (facing the sprite) before the hurt request; sprite AI; projectiles | Soma's facing; knockback goes away from it |
| `invincibilityTimer` | contact damage is skipped while non-zero | set to 60 on a hit, counted down by Soma |
| `xVelocity`, `yVelocity` | contact `ON_TOP` (yVelocity ≤ 24), sprite AI (INFERRED: various) | written in Samus's units |
| `pose` | `SpriteUtilCheckSamusDamagingPose` (screw, speed, shinespark), the door wrapper at `0x0806BFC4` (pose 0x17 = elevator, review C6), morph/hanging checks in AI, graphics, arm cannon | only 0 or 4. **Elevators are detected inside Samus's standing pose handler, so Soma cannot ride an elevator yet** (review N1) |
| `speedboostingCounter`, `shooting`, `armCannonDirection` | AI and projectiles | zeroed or left alone |
| `gEquipment.currentEnergy` | HUD, death (`currentEnergy == 0` → hurt request → dying pose) | Fusion's damage writes it; death hands the body back to Samus's code |

Lost while the flag is set, because `SamusUpdate` and the pose handlers no longer run (VERIFIED by reading `SamusUpdate`):
- `SamusHazardDamage`: acid, lava and heat do no damage (review C8);
- `SamusCheckNewProjectile`, beam charge and weapon highlight: B is the swing, and no beam or missile is fired;
- shinespark and speed booster timers;
- elevators;
- scripted poses that Fusion requests through `SamusSetPose`: save pad, navigation pad, recharge, ability download,
  Zazabi or Yakuza grabs, Omega. With the flag set they are dropped. **A save station will not save while Soma is
  active. This has not been run, but it follows from the code.**

## Next steps, most valuable first

1. A whitelist in `soma_set_pose` for scripted poses: save, navigation, recharge, download and elevator. Either hand
   the body to Samus's handler for the duration (drop the flag, restore it after), or write Soma versions. Without
   this, Soma cannot save in Fusion.
2. Elevator detection (`ClipdataCheckCurrentAffectingAtPosition` under the feet, as `SamusStanding` does), then pose
   0x17.
3. Hazard damage: a Soma drain using `ClipdataCheckCurrentAffectingAtPosition`.
4. Combine with the `soma-gfx` unit (no shared patch sites: it patches `0x0800C594` and `0x0800DF94`), so his
   sprite draws.
5. Measure the ASSUMED constants in Aria: terminal speed, jump-cut rule, knockback, i-frames, swing timing. Then add
   the ceiling test, slide, double jump and crouch box.
6. Decide the RAM home: `0x03006000` is a guess, and it is MARS's pool.

## Decisions for the lead

- How does Soma open Fusion's hatches: any weapon swing (as built here), a specific soul, or a beam-like projectile?
  How does he meet Fusion's security levels?
- Does Soma use Fusion's energy while he is in Fusion, or his own HP with a damage scale (study D5)?
- Should a death in Soma mode play Samus's death sequence (as built) or a Soma one?
