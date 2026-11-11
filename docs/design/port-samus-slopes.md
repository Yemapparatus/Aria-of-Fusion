# Samus on Aria's exact ground (test unit samus-slopes)

Status: test unit, emulator-measured in three Aria rooms, one hour of work on 2026-11-11. Builds on
`port-samus-proto.md` (Fusion's own Samus code run inside Aria) and `port-samus-collision.md` (the host bridge).

Files:
- `src/kernel/testhooks/samus-slopes/`: a copy of `samus-proto` (symbols renamed `sslp_`), plus the bridge as target
  code and two new Fusion patches. Built only with `--test-hooks samus-slopes`.
- `tools/spikes/samus-slopes/run_slopes.py` (build an image with a cold-boot arrival, run one tracer session with a
  key script, read the unit's per-frame log), `summarize.py` (feet against the true floor, per surface kind).
- Outputs: `build/samus-slopes/run-<name>.json`, screenshots `build/samus-slopes/<name>-*.png`.

```sh
python3 tools/spikes/samus-slopes/run_slopes.py --arrival castle-corridor-00-00 --name cc-final-centre --centre \
    --script "_40,L45,L20,Sstairs,L65,_20,R50,R60,_10"
python3 tools/spikes/samus-slopes/summarize.py cc-final-centre
```

## Summary

1. **The bridge runs on the GBA.** Two Fusion functions are replaced by trampolines (`push {r4}; ldr r4, =f;
   mov r12, r4; pop {r4}; bx r12`, 16 bytes, guarded): `ClipdataProcessForSamus` (vanilla 0x08068B1C) and
   `SamusCheckCollisionAtPosition` (0x0800A4E0). Both answer from Aria's cells through Aria's own `sub_08001A00`
   (0x08001A00), which reads the tileset at EWRAM 0x0200E0D0 itself, so the 4-byte offset the research found is
   handled by Aria's code, not re-implemented. VERIFIED: images build, she stands, runs, jumps and lands in three
   rooms; no crash in the rooms tested.
2. **Two corrections to the host bridge were needed on the target** (VERIFIED by emulator logs, both now in the unit):
   - Its flat-floor answer walked up to 64 px through solid. On the target this let her climb a wall: 480 px up a
     wall in castle corridor 00-00. Now limited to Fusion's own 16 px block top.
   - For an air point it answered the point itself. Fusion's callers probe 16 px above a solid point and add 16 px
     back (`nextY + BLOCK_SIZE - ONE_SUB_PIXEL`, mf samus.c), so the unit now answers (exact floor top within 16 px
     below) - 16 px.
3. **1:1 slopes fail the bar** (run s11, `--centre`): running down she floats up to 6 px, and standing at one spot
   she jitters 8 px between two heights. Fusion's downhill and uphill probes (a fixed 16 px window, 1:1 slopes over
   16 px blocks) do not follow 8 px 1:1 segments. Needs the snap sites of option C, or her slope code re-done.
   VERIFIED (log), cause INFERRED.
4. **Result on the 1:4 stairs of 00-00, best mode** (`--centre`, below): flat floor worst +0.25 px (55 of 200
   frames at +0.25, the rest 0), stairs (1:4 slope cells) worst -1.0 px, 71 of 81 frames at +0.25 px. Twelve frames
   where her centre is over an air cell of the stairs float 1-2 px. **Meets the 1 px bar on the slope cells, misses it
   by 1 px on 12 junction frames.** VERIFIED (log of every frame, `run-cc-final-centre.json`).
5. **Fusion's default stands her on a foot edge, not her centre.** Her ground probe is at x +-30 sub-px (7.5 px; mf
   `sSamusCollisionOffsets`), so on a slope she stands at the edge's height: measured -1.75 px (floating) on 88 of
   112 frames on 1:4 stairs with exact answers, and +9 px (sunk) for 2 frames at a stair junction. On a 1:1 slope this
   is up to 7.5 px (INFERRED from the offset; one 1:1 descent measured -3 to -7.75 px for 3 frames before landing).
   The `--centre` option (unit control byte CTL+0x2A bit 0) answers the slope height under her centre when the probe
   is within 32 sub-px of it. It is a test switch, not a design decision.
6. **Frame cost:** her physics and collision, where every bridge call happens, take 8-9 scanlines a frame on flat
   ground (as in samus-proto, which measured about 9), and up to 23 (default) or 29-31 (`--centre`, and in
   bound-00-07) after the air-point fix, which scans pixel by pixel through Aria's lookup. 6-7 bridge calls a frame.
   The whole hook with drawing and the measurement log is 37-89 lines. VERIFIED (VCOUNT differences in the unit).
   Making the air-point scan skip whole empty cells changed nothing measurable (run cc-final-centre2: 21 and 31 lines,
   same errors), so the extra cost is elsewhere: INFERRED, the flat walk-up loop and the centre scan, each a call into
   Aria's lookup per pixel. Not profiled further.

## What was run (all VERIFIED unless marked)

mGBA 0.10.5 through `tools/sram_trace.py`, one session at a time, each under 60 s, narrowed IWRAM swap, drawing on,
Soma's entity following her (so Aria's camera follows). Her start is where Soma stands. "Feet" = (y sub-px + 1) / 4;
"floor" = first floor-solid pixel under her centre (scan from 12 px above her feet, through the same cell rules);
error = feet - floor, only in ground poses (standing, turning, running). The truth is the bridge's own pixel rule,
which the host test matched against a brute force of Aria's probes on all 271 layers (port-samus-collision.md); on the
target it is ASSUMED to be the same rule.

| Run | Room | Surface | Worst error, default | Worst error, `--centre` |
|---|---|---|---|---|
| cc-final / cc-final-centre | castle corridor 00-00 | flat | +9.0 px (2 frames, stair junction), else 0 to +1 | +0.25 px |
| same | 00-00 | 1:4 slope cells (0xC5-0xF5: the visible stairs) | -1.75 px on 88 of 112 frames; +2.25 px peak | -1.0 px; 71 of 81 frames +0.25 |
| same | 00-00 | air cell under centre on the stairs | -1.75 px | -2.0 px (12 frames) |
| b0007v2 | bound-00-07-left | 1:1 slope (0x45), standing | 0 px (12 frames) | not run |
| dh-jump | dance hall 03-23 | ceiling (bottom face at y 111, on the 16 px grid) | jump stops with her head 0.25 px below the face, ASSUMING the mid-air box top of 28 px (mf type 1, -112 sub-px); 2.75 px into it if the standing 31 px top applies | not run |
| dh-jump | 03-23 | landing from a jump onto flat floor | 0 px | |
| s11 | bound-00-07-left | 1:1 slope (0x45), running down it to the left at 3 px a frame | | **fails**: -0.75 to -6.0 px (she lags above the surface on 20 of 35 frames; 15 at +0.25); standing still at one spot (x 164.5) she **jitters 8 px** (feet 179 / 187) frame to frame; she then runs off its end, falls 40 px and lands on a 0x41 cell at 0 px |
| c-bound-04-15/06-34/09-24-left | three boundary rooms | flat, runs both ways | | 0 px (527 frames) |
| ow | the room right of bound-06-34 (the banner "Floating Garden" shows; Soma's following entity crossed the exit) | one-way cell (0x01) at y 160: stand, then down + A | | stands at 0 px; down + A crouches and drops through it (Fusion's `PASS_THROUGH_BOTTOM` path works on Aria's one-way cells) |
| ow | same | drop of 96 px onto a lower one-way cell at y 256 | | lands at 0 px; a jump from it (39 px, no high jump) lands back at 0 px |

Not measured (no time, or the room did not have it within reach):
- **1:2 slopes, ceiling slopes, jumping up through a one-way platform, 8-mod-16 ledges.** No 8-mod-16 ledge was met:
  all floors walked on were on the 16 px grid (160, 176, 256, 672, 704). So the bar "no float or sink on 8-mod-16
  ledges" is **not tested**. Running along a 1:1 slope was not logged (only standing on one).

Problems seen:
- **Room edges.** In bound-00-07 she walked past the room's right edge (x 248-263, the exit). Aria's lookup clamps to
  the last column (30 cells for a one-screen room), which there is a 13 px step with a slot, so she stood inside
  phantom ground for 190 frames. This is the edge, not the bridge; a crossing would normally take her first.
- **Leaving the room breaks the test harness.** In the dance hall both runs that went through a door end with every
  read of the unit's EWRAM control block and log as 0xFFFF and the menu byte 0. ASSUMED: the next room's load uses
  EWRAM 0x0203xxxx, where samus-proto put its buffers (port-samus-proto.md calls them ASSUMED free). The log is at
  0x0203D400-0x0203F1FF, also ASSUMED free.
- **Her sprite is drawn too high.** Screenshots `cc-final-centre-stairs.png` (1:4 stairs) and `b0007v2-end.png`
  (standing on a 1:1 stair, log error 0) show Soma, whose entity is placed at her position, standing on the stairs,
  and her small sprite well above and left of him (roughly 25-40 px). I looked at both pictures. Her position (the
  log) is on the surface; the drawing offset belongs to the samus-gfx/proto drawing path. INFERRED, not checked.

## What Fusion's query interface cannot express

Fusion asks one point at a time and gets back a clip type out of a fixed set built for 16 px blocks; the callers then
do 16 px arithmetic on the answers (about 55 sites in 15 functions, port-samus-collision.md).

| Aria surface | Why it does not fit | Cost |
|---|---|---|
| **Ceiling slopes** (0x43/0x47, 0x83-0xF7 with bit 1; 3,000+ cells) | Fusion has no ceiling slope type. The bridge answers SOLID with the exact solid flag, so she does not pass through, but her head stops on a flat face and she cannot slide along it | head bonks and stops early by up to 7 px under a sloped ceiling (INFERRED); a jump never follows the slope |
| **1:4 slopes and off-phase 1:2 segments** | Fusion's slopes are 1:1 and 1:2 over a 16 px block; the type picks Fusion's walking speed and pose. The bridge maps 1:4 to "slight" | she walks them at Fusion's slight-slope speed; height is exact only because `SamusCheckCollisionAtPosition` is replaced, not because the type fits |
| **8-mod-16 floors, walls and ceilings** (1.5 % / 2.8 % / 3.8 %) | Wall pushes (`unk_a670`) and ceiling snaps still put her on the 16 px grid; only the two replaced functions are exact | walls and ceilings off the grid push her to the wrong face, up to 8 px (INFERRED; not measured here) |
| **Foot-edge probing on slopes** | Fusion stands her at the height of a foot edge 7.5 px from her centre | 1.75 px off on 1:4, 7.5 px on 1:1 unless the centre option or an equivalent is kept |
| **Entity platforms** (moving platforms, at least 42 objects) | Not clipdata at all; Aria keeps a list of up to 7 platform entities (port-samus-collision.md) | she falls through them; not handled |
| **Breakable-wall overlay** | Read through Aria's own lookup, so it is answered | none seen |
| **Water, effect cells** | Not wired: `ClipdataCheckCurrentAffectingAtPosition` and `ClipdataGetGroundEffect` are still Fusion's, reading the empty 64 x 64 clip room | no underwater physics in Aria water yet |

## Next steps

1. Profile the extra 4-20 lines (per-pixel calls into Aria's lookup in the flat walk-up and the centre scan; step them
   by cell).
2. Replace the wall and ceiling snap sites (option C of port-samus-collision.md), then run the same logs in rooms
   with one-way platforms, 8-mod-16 ledges and ceiling slopes (room numbers in `build/samus-collision/census.txt`).
3. The lead to choose whether Samus stands on her centre (Aria's rule, the `--centre` option) or on her foot edge
   (Fusion's rule) on slopes.
4. Move the test buffers out of 0x0203xxxx, or stop the follow before a door, so runs survive leaving a room.
