# Port: more of Soma's body on the station (soma-moves)

Date: 2026-11-11 (one-hour push). Prototype only: a test unit that no default image includes.
Tags: **VERIFIED** (run or read in this session, method given), **INFERRED**, **ASSUMED**. Everything ran in mGBA
0.10.5 (HLE BIOS) through `tools/sram_trace.py`. Nothing ran on hardware. Positions are Samus's sub-pixels (4 per px,
64 per block); `y` is the feet.

| Piece | Where |
|---|---|
| Test unit | `src/kernel/testhooks/soma-moves/` (a copy of `soma-proto/`, renamed symbols `sm_*`, functions `somam_*`) |
| Driver | `tools/spikes/soma-moves/run.py` (`build`, then one script per session; `SOMA_ARRIVAL`, `SOMA_ABIL`, `SOMA_OFF`) |
| Output | `build/soma-moves/` (per-frame JSON logs, screenshots; git-ignored) |

It patches the same five words as `soma-proto` (vanilla `0x0828FD00`-`0x0828FD18`), so the two units cannot be built
into one image. Flag byte `0x03006000` as before; new state bytes `+0x22`-`+0x2F` (see `struct SomaState`).

## Result

| Item | Status | Evidence |
|---|---|---|
| Crouch (DOWN on the ground) | **Works** | `crouch`, Docking Hall: pose 7, x stays 1888 with DOWN+LEFT held 30 frames (no crouch-walk, as Aria); stands on release. VERIFIED |
| Slide (DOWN+A, ability bit 1) | **Works** | `slide`: x 1888 to 1675 = **53.25 px in 17 frames** (target 53.6, review C2). Hurt box top while sliding −14 px (`drawDistanceTop` −56 sub-px). Ends crouched. VERIFIED |
| Back-dash (L, ability bit 0) | **Works** | `backdash`: x 1534 to 1361 = **43.25 px in 22 frames**, first frame 3.5 px (target 43.1 px, peak 3.59 px/f, study). VERIFIED. The curve between is a linear slow-down: ASSUMED |
| Double jump (A in the air, ability bit 2) | **Fires; full height not measured** | `djelev` (Sector 1 room 41, x 935, ground y 1215): single jump rises **51.75 px** (VERIFIED, and the same in the Docking Hall). Second press after the apex: he rises again from y 1022 to 944, where the ceiling stops him (ceiling counter +1). Every room tried had a ceiling below the full height. Impulse −4.1 px/f is the study's figure; with the review's gravity the apex is about 51.75 + 37 = 89 px, against 86.9-87.3 measured in Aria (INFERRED). With `SOMA_ABIL=0` or `3` the second press does nothing (VERIFIED, `noabil`, `djelev`) |
| Abilities off | **Works** | `SOMA_ABIL=0` (`noabil`): L and DOWN+A do nothing; he crouches only. VERIFIED |
| One-block passage (16 px) | **Works by slide chain** | `passage`, arrival `md-s2-passage-b-md` (Main Deck room 68): he arrives crouched, and 14 DOWN+A presses carry him x 224 to 1024 at y 383 (feet in the 16 px tunnel, block row 5) and through the far door into room 59. He never stands inside (move stays crouch/slide). VERIFIED (log; screenshot `passage-md-s2-passage-b-md-9.png` shows the one-block tunnel). The hero sprite is not visible there: Samus's graphics are still drawn and pose 7 is not her crouch frame in a tunnel (graphics are another task) |
| Passage with bomb blocks | **Blocked** | `md-s2-passage-md` (room 55): the tunnel is filled with bomb blocks (screenshot `passage-md-s2-passage-md-end.png`); the slide stops after 1.75 px. Soma cannot open them. VERIFIED |
| Morph-ball tunnel near an arrival | Same as above | The passage arrivals are the morph-ball tunnels near arrivals; no other one tried |
| Ceiling | **Works** | `jump1` at x 1888, Docking Hall: rise stops at **35.75 px** with the head exactly on the block edge (head y 448 = block row 7), ceiling counter +1, then falls and lands. Also at y 832 in room 41. VERIFIED |
| Elevator ride | **Works by handover** | `elevup`, arrival `md-s1-elev-s1`: the ride-in is left to Samus's code (pose 0x17 at take-over), ends at y 1023, pose 0x39 (facing the screen) until a direction is pressed, then Soma again (frame 310). UP on the platform at x 608: handover at frame 377, ride up, **room 1/41 to 0/28** at frame 629, arrival on the platform at y 639. VERIFIED |
| Save pad | **Works by handover** | `savedo`, arrival `s1-save-room`: he jumps onto the floating platform (y 598), it sinks, Fusion asks for pose 0x20, handover at frame 285, prompt "Save data?", A: pose 0x35 (saving), screenshot shows "Save complete.", LEFT: back to Soma at frame 852 and he walks off. VERIFIED (screenshots `savedo-s1-save-room-9.png`, `-11.png`) |
| Recharge pad | **Not run** | Same path as the save pad (the pad asks for 0x21 or 0x22 through `SamusSetPose`, which hands over). INFERRED from mf `recharge_pad.c`; no arrival near one was tried |
| Hazards | **Not built; read only** | see below |
| Ladders, ledge grabs | **Not built; read only** | see below |

### Bug fixed in the copy (affects soma-proto too)

`soma-proto` writes `xVelocity` and `yVelocity` in sub-pixels per frame. Fusion's unit is 1/8 sub-pixel per frame
(mf `include/macros.h`, `SUB_PIXEL_TO_VELOCITY` = ×8). VERIFIED reading. Effect, VERIFIED in `savejump` before and
after: a jump from the save pad's base reported `yVelocity` 20 (≤ 24 is "on top" in the sprite contact code), so the
pad snapped him back every frame and he could not jump off it. With ×8 he jumps off and lands on the platform.

## How it works

- **Moves** (`somam_update`): a move byte (0 normal, 1 crouch, 2 slide, 3 back-dash). Crouch and slide use a 14 px box
  for terrain and hurt (hurt boxes 12×14 and 16×12 are measured in Aria; using 14 px for terrain is ASSUMED, and must be
  under 16 px for the tunnels). He stands up only when a 28 px box fits; DOWN+A from a crouch starts the next slide
  (Aria's chain, `port-terrain-fit.md`). Slide 3.125 px/f for 17 frames (Aria decelerates; not modelled). Back-dash
  starts at 3.59 px/f and slows by 0.155 px/f each frame for 22 frames. The ceiling probe uses the current height.
- **Arriving under a low ceiling**: on (re)seed, if a 28 px box does not fit and a 14 px box does, he starts crouched.
  Without this, the passage arrival put him standing with his head in the tunnel roof; the side probes pushed him back
  through the door (VERIFIED in the first `passwalk` run: x 224 to 167 and back into room 2/24).
- **Handover to Samus's code** (`ride` byte). Three entries:
  1. Grounded and UP or DOWN newly pressed over an elevator block (`ClipdataCheckCurrentAffectingAtPosition(y + 4, x)`
     high short 2 = up, 1 = down; vanilla `0x08068E70`, mf `clipdata.c` brief, INFERRED address, VERIFIED working):
     write pose 0 and call `SamusUpdate` the same frame. Her standing handler sees the same input and starts the ride,
     exactly as in mf `SamusStanding`.
  2. A sprite asks for a scripted pose through `SamusSetPose`: save pad 0x20, recharge or security 0x21 and 0x22,
     0x34-0x3B (security unlock, saving, navigation, download, recharge, facing the screen, Habitation Deck).
  3. Taking over while Samus is already in one of those poses (an elevator arrival rides in).
  While handed over, all five hooks run Samus's routines. When her pose is no longer scripted, Soma re-seeds from her
  position. **While handed over, Samus's sprite and physics are what plays**: with the `soma-gfx` unit it would be his
  sprite only for the poses that unit maps (INFERRED).

## Hazards (item 4): what Fusion does, what he does today

Read in mf `src/samus.c` `SamusHazardDamage` (vanilla `0x08006290` by its brief) and `include/constants/clipdata.h`.
VERIFIED reading; not run.

| Hazard (clip low byte) | Samus | Soma as built |
|---|---|---|
| Acid (3) | no suit: damage every frame; Varia: every frame; Gravity: every 3 frames | nothing: `SamusHazardDamage` is called only from `SamusUpdate`, which does not run while the flag is set |
| Lava (2) | no suit: every other frame; Varia: every 4 frames; Gravity: none | nothing |
| Heat and cold rooms (4, 6), cold with knockback (5) | damage on a timer without the suit; 5 also knocks her back every 1.45 s | nothing |
| Water (1) | `SamusUpdatePhysics` sets slowed physics (still runs) | ignored: Soma's own constants do not read `gSamusPhysics` |

Cheapest sensible behaviour: call `ClipdataCheckCurrentAffectingAtPosition(y, x)` once a frame in `somam_update` and
apply the no-suit rows to `gEquipment.currentEnergy` with Fusion's timers, scaled by Soma's own resistances once those
exist; slow him in water by halving walk and gravity until a water soul (Aria has none needed for the station; the
lead decides). About 0.3 aw (INFERRED).

## Ladders and ledges (item 5)

Read in mf (VERIFIED reading); not run.

- **Ledge grab**: Samus hangs from a ledge from her mid-air handler (pose 0x18). Soma never enters it: at a ledge he
  falls or lands on top. He needs no grab where his jump reaches: 51.75 px clears a 3-block (48 px) ledge
  (`port-terrain-fit.md`); 4 blocks need the double jump. Cheapest: no grab, as in Aria. Rooms that only a grab
  solves are a logic question, not code.
- **Wall ladders and ceiling ladders** (movement clip 3 and 5): Samus's handlers grab them. To Soma they are whatever
  their collision type is: a non-solid ladder is passed through; a ceiling ladder (monkey bars) with solid clip is a
  ceiling. Not run, so what each ladder room does with him is unknown. Cheapest sensible: wall ladders as nothing
  (he jumps or double-jumps), ceiling ladders as a walkway only if a room needs it (a later Soma "hang and move"
  state; Aria has no such move). Which Fusion rooms need them is open.

## Method and limits

- Images (one build at a time): `SOMA_ARRIVAL=<arrival> python3 tools/spikes/soma-moves/run.py build`, arrivals
  `md-docking-hall`, `md-s2-passage-md`, `md-s2-passage-b-md`, `md-s1-elev-s1`, `s1-save-room`. Scripts: `crouch`,
  `slide`, `backdash`, `jump1`, `djump`, `noabil`, `passwalk`, `passage`, `elevup`, `djelev`, `savejump`, `savedo`.
  Ability byte `+0x22` defaults to 7 (all three).
- Vanilla control runs (`SOMA_OFF=1`): `elevup` (Samus rides in to y 1023, pose 0x39), `savepad`.
- Not run: `make test` (no default image or check changed); the recharge pad; any hazard; any ladder; the slide hurt
  box against an enemy; the double jump to its full height; down elevators (same code path as up).
- The save actually wrote the emulator's save file under `build/soma-moves/`; nothing outside `build/` was touched.

## Decisions for the lead

- Elevators and pads hand the body to Samus's code for the sequence. Accept that (cheap, and the save works today), or
  want Soma versions of each sequence (his own sprite and timing)?
- Bomb-block passages (`md-s2-passage-md`): give Soma a way to break bomb blocks (which soul or weapon), or keep that
  passage Samus-only in logic?
- Hazards: which of Soma's souls stand in for Varia and Gravity?
