#!/usr/bin/env python3
"""samus-slopes spike: the jump the castle's 45 degree stairs swallow (docs/design/m5-samus-castle.md 18).

The lead's play reports of 2026-11-12 and 2026-11-14: "Jumping while standing on stairs - sometimes she doesn't
really jump", "most reliably when jumping while walking up them". The room of the lead's video is the Castle
Corridor (00-05), whose staircases are 45 degrees (Aria cells 0x41 and 0x45) where 00-00's, which `samus-stairs`
drives, are 1:4.

She is walked there on her own legs -- New as Samus, the ride, the crossing, the elevator into 00-04, then RIGHT
through the door -- and the room-name banner is waited out (it holds the player for about four seconds; a probe
that does not wait reads a frozen hero and concludes nonsense). Then four jumps are pressed and the poses of the
four frames after each are printed:

  1 standing on the flat below the stairs      2 running on the flat below them
  3 running up the 45 degree stairs            4 standing on those stairs

Measured on the demo image of `make demo-mars` (2026-11-14): 1, 2 and 4 jump; **3 does not** -- her pose goes
SPOSE_STANDING and back to SPOSE_RUNNING while Fusion's own input words show the button edge arriving
(held 0x11, changed 1). Built with SM_MUT_NO_SNAP (the floor snap off) all four jump, which is what names the
snap as the cause.

    python3 tools/spikes/samus-slopes/jump45.py            # the build as it is
    DEF=SM_MUT_NO_SNAP python3 tools/spikes/samus-slopes/jump45.py

DEF builds a variant with that define set (DEFVAL gives it a value other than 1).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C, adventure_play as AP, heroes_play as H, demo_world as W  # noqa: E402
import sram_trace as T  # noqa: E402

SD = 0x02035800 + 0x1244           # her gSamusData in the swap buffer: +1 pose, +0x18 y, +0x1E slopeType, +0x20 standing
CTL = 0x0203B000
OUT = os.path.join(ROOT, "build", "samus-slopes")
JUMP = {0x04, 0x09, 0x0A, 0x0B, 0x0C, 0x1E, 0x1F, 0x20}   # mf SPOSE_MID_AIR, _STARTING_SPIN_JUMP, _SPINNING, ...
BANNER = 270                       # frames the room-name banner holds the player
DEF = os.environ.get("DEF")


def main():
    opts = dict(C.base_opts("mars-demo"))
    opts.update(W.starts())
    if DEF:
        opts["defines"] = {DEF: int(os.environ.get("DEFVAL", "1"))}
    img, _ = C.build_variant("jump45" + ("-" + DEF if DEF else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    t = T.Tracer(img, os.path.join(OUT, "tmp-jump45"), timeout=60)
    P = []
    p = AP.Play(t, P)

    def st():
        return (t.read(SD + 0x16, 16) / 4.0 - 64, t.read(SD + 0x18, 16) / 4.0,
                t.read(SD + 0x20, 8), t.read(SD + 1, 8), t.read(SD + 0x1E, 16))

    def press(keys, label):
        b = st()
        t.keys(keys)
        poses = []
        for _ in range(4):
            t.run(1)
            poses.append(st()[3])
        t.keys("RIGHT" if "RIGHT" in keys else "none")
        for _ in range(14):
            t.run(1)
        print("%-30s x %7.2f y %7.2f standing %d pose 0x%02X slope %04X -> %s  %s"
              % (label, b[0], b[1], b[2], b[3], b[4], " ".join("%02X" % q for q in poses),
                 "JUMPED" if any(q in JUMP for q in poses) else "NO JUMP"))
        return any(q in JUMP for q in poses)

    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "S")
        W.ride_in(p, P, "r")
        W.step_off_and_board(p, 0, P, "b")
        W.elevator_to_castle(p, P, "c")
        t.keys("RIGHT")
        for _ in range(100):
            t.run(1)
            if W.a_room(t) == (0, 5):
                break
        t.keys("none")
        t.run(BANNER)
        ok = [press("A", "1 standing on the flat")]
        t.keys("RIGHT")
        t.run(8)
        ok.append(press("RIGHT+A", "2 running on the flat"))
        t.keys("RIGHT")
        for _ in range(40):
            t.run(1)
            if st()[1] < 410:
                break
        ok.append(press("RIGHT+A", "3 running up the 45 stairs"))
        t.keys("none")
        t.run(20)
        ok.append(press("A", "4 standing on the 45 stairs"))
    finally:
        t.close()
    print("\n%d of 4 jumps started%s" % (sum(ok), "" if all(ok) else "   <- 3 is the lead's fault"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
