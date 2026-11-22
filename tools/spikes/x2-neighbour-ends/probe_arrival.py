#!/usr/bin/env python3
"""Spike (lane X2): the frames after a cold-boot arrival at a neighbour-door end, and after a vanilla walk into the
same room, side by side: the player's screen x, y, the camera, the menu state and the input priority per frame.

    python3 tools/spikes/x2-neighbour-ends/probe_arrival.py IMAGE [FRAMES]   # an x-nbr image (cold boot into its
                                                                             # first end); prints one line a frame
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks.aria_crossing import P, A_PRIO, A_CAM_X, A_CAM_Y, sx  # noqa: E402
import sram_trace as T  # noqa: E402

WATCH = [(C.A_ROOM, 32), (C.A_GS, 8), (C.A_MENU, 8), (A_PRIO, 8), (P + 0x42, 16), (P + 0x46, 16), (A_CAM_X, 16),
         (A_CAM_Y, 16), (P + 0x58, 8), (C.A_PUPD, 32)]


def main(argv):
    img = argv[0]
    n = int(argv[1]) if len(argv) > 1 else 300
    out = os.path.join(projconfig.BUILD, "x2-probe")
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    try:
        rows, _ = t.frames(n, WATCH)
        last = None
        for r in rows:
            v = r["v"]
            line = (v[0], v[1], v[2], v[3] >> 2, sx(v[4]), sx(v[5]), v[6], v[7], v[8] & 0x40, v[9] != 0, r["lit"])
            if line != last:
                print(r["frame"], "room 0x%08X gs %d menu %d prio %d px %d,%d cam %d,%d left %d pupd %d lit %d" % line)
            last = line
        t.shot(os.path.join(out, "end.png"))
    finally:
        t.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
