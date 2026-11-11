# soma-all: Soma in Fusion, all prototype pieces in one unit (TEST ONLY)

Date: 2026-11-11, one-hour push. Unit `src/kernel/testhooks/soma-all/`, spike `tools/spikes/soma-all/run.py`, outputs
`build/soma-all/`. Not part of any normal build; built only with `--test-hooks soma-all`.

## What was merged

| Piece | From | How |
|---|---|---|
| Movement, fixed velocities (x8), crouch, slide, back-dash, double jump (ability byte `0x03006022`), ceiling, elevator and pad handover | `soma-moves/soma.c` | three-way merge (`diff3`, base `soma-proto/soma.c`) with soma-weapons; all symbol prefixes unified to `sa_` |
| Three weapon classes from Aria's weapon table at run time, Fusion damage types, ATK/10 with remainder, thrown soul as a Fusion missile (UP+B), blocks and hatches through `ClipdataProcess` | `soma-weapons/soma.c` | same merge; the swing starts only when `move == 0` (not while crouched, sliding or back-dashing) |
| Drawing and animation from Soma's own state, short-sword sheet in the swing | `soma-hero/soma_hero_gfx.c` -> `soma_all_gfx.c` | animation state moved from `0x03006040` to `0x03006070` (`0x03006040` is the weapon state); swing clock now the weapon clock (counts up, length per class) |
| HP and MP in Fusion's HUD | `soma-hud/hud.c` | unchanged except names; `soma.c` now fills the mailbox `0x03007FE0` every frame |

IWRAM used (ASSUMED free, same evidence as soma-proto: the soma-in-fusion canary): `0x03006000-0x03006037` Soma state,
`0x03006040-0x0300606A` weapon state, `0x03006070-0x0300607B` animation state, `0x03007FE0-0x03007FE5` HUD mailbox
(do not combine with front-probe). Hooks: the five pointer-table words of soma-moves, SamusDraw (`0x0800C594`) and
TransferSamusGraphics (`0x0800DF94`) replaced whole as in soma-hero, HudDraw (`0x08072768`) as in soma-hud.

## New in this unit

- **HP and MP of his own.** Seeded to 320 HP and 120 MP (ASSUMED figures, Aria's start values not re-measured). On a
  hurt request the damage is Fusion's energy drop this frame (energy snapshot at the start of `soma_update`); it comes
  off Soma's HP and **Fusion's energy is put back (kept untouched)**. When the hit would take HP to 0, Fusion's energy
  is set to 0 and the old soma-proto death hand-over runs. A soul costs 5 MP (ASSUMED figure).
- **Invincibility double countdown fixed:** `soma_update` no longer decrements `invincibilityTimer`.

Animations used (indices into Aria's list, from soma-hero): stand 0, walk 1, walk start 26, stop 25, turn 24, take-off
50, rise 12, fall 13, crouch down 9, crouch 2, stand up 10, swing 4, swing end 5.
**Nearest-animation stand-ins (Aria's own not located):** slide draws crouch (9 then 2); back-dash draws walk stop (25);
heavy and thrust swings draw the same swing animation and short-sword sheet as the sword class (the swing's box and
timing are per class; the picture is not); hurt draws falling (13) with the blink.

## Tour results (all VERIFIED by tracer logs in `build/soma-all/*.json` and screenshots I looked at)

Build: `python3 tools/spikes/soma-all/run.py build [arrival]` built without errors; `combined.json` lists all eight
`test-soma-all-*` patches.

Docking Hall (`tour`, rooms 3 and 6):
- Walk: animation 26 then 1, x falls at 6 sub-px per frame.
- Jump: take-off 50, then fall 13, lands; pose 4 in the air.
- Slide (DOWN, DOWN+A): move 2 then crouched; x 1515 -> 1315 sub-px from the slide start (about 50 px). Screenshot 6
  shows him crouched low.
- Back-dash (L): move 3, x 1315 -> 1487 sub-px (43 px), animation 25.
- Three classes: weapon state class read 0, 1, 2 for the three selected weapons (indices found at run time from the
  built image's copy of Aria's table, record +8). Screenshots 14 and 18 show Soma with the sword drawn.
- Soul (UP+B): souls 0 -> 1, MP 120 -> 115; the HUD shows 320 and 115 afterwards (screenshots).
- Walked from room 3 into room 6 through the left exit. This tour does **not** show a hatch opened by a swing (that exit
  needed none).

Sector 1 save room (`hit` and control `hatchctl`, rooms 19 and 21):
- **Hatch:** with a swing at the hatch (LEFT 3, B, LEFT 120) he walks into room 21; without the swing (control) he
  stops at x 280 in room 19. So the swing opened the hatch.
- **Hit:** a sprite (slot 1, id 115) moved onto him: HP 320 -> 226 in the HUD (screenshot 9 shows 226 and Soma knocked
  back), **Fusion energy stayed 99**, hurts 1, invincibility 59, 58, 57 ... one per frame (the double countdown is gone),
  falling animation for the 17 knockback frames, then stand.

## What does not work or was not done

- **Hurt animation:** none of his own; falling plus blink stands in (task 3 not done).
- **Death:** not changed (task 4 not done). VERIFIED by the `death` script (HP poked to 1, then a contact): HP 0,
  Fusion energy set to 0, pose 62 from the next frame, game mode 8 about 230 frames later, then back to room 19 with
  energy 99. Screenshots `death-s1-save-room-11.png` and `-12.png` show the death sequence drawing several overlapping
  Soma copies and coloured fragments on black and then on white: garbage, as soma-hero reported. Not fixed.
- Slide, back-dash, heavy and thrust have no animation of their own (stand-ins above).
- Damage per hit is Fusion's figure (94 from one contact here), not scaled to Aria's HP range: one big contact took
  29 % of his HP. ASSUMED acceptable for a test, not tuned.
- The double jump, ceiling, elevator and save-pad handover came over unchanged from soma-moves but were **not re-run**
  in this unit.
- HP and MP never refill; MP has no regeneration.
- `make test` was not run (the push rules say not to run it into the default folders).

## How to reproduce

```sh
python3 tools/spikes/soma-all/run.py build                       # Docking Hall image
python3 tools/spikes/soma-all/run.py tour                        # build/soma-all/tour-md-docking-hall*.{json,png}
python3 tools/spikes/soma-all/run.py build s1-save-room
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/run.py hit
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/run.py hatchctl
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/run.py death
```
