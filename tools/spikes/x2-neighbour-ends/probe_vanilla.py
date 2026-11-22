#!/usr/bin/env python3
"""Spike (lane X2): a vanilla door entry from a transition room into its neighbour, keys released at the door, frame
by frame (screen x, y, camera, menu state, input priority), to set beside probe_arrival.py's crossing arrival.

    python3 tools/spikes/x2-neighbour-ends/probe_vanilla.py SS-RR SIDE [hero]
        # cold boot into bound-SS-RR-<other side>, walk across and through the SIDE door (vanilla), then let go
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import x_crossings as X  # noqa: E402
import sram_trace as T  # noqa: E402
from probe_arrival import WATCH, sx  # noqa: E402


def main(argv):
    room, side = argv[0], argv[1]
    hero = argv[2] if len(argv) > 2 else "soma"
    other = "right" if side == "left" else "left"
    out = os.path.join(projconfig.BUILD, "x2-probe")
    C.set_out(out)
    start = "aria/bound-%s-%s" % (room, other)
    links = X.write_links(os.path.join(out, "links-none.json"), [])
    img, _ = C.build_variant("x2-vanilla-%s-%s" % (room, hero), units="all", hero_units=True,
                             cold_boot_arrival=start.replace("/", ":", 1), cold_boot_hero=hero, links=links)
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    try:
        t.until(400, C.A_PUPD, 32, "!=", 0)
        t.until(200, C.A_MENU, 8, "==", 1)
        r0 = t.read(C.A_ROOM)
        t.keys(side.upper())
        t.until(600, C.A_ROOM, 32, "!=", r0)
        t.keys("none")
        rows, _ = t.frames(160, WATCH)
        last = None
        for r in rows:
            v = r["v"]
            line = (v[0], v[1], v[2], v[3] >> 2, sx(v[4]), sx(v[5]), v[6], v[7], v[8] & 0x40, v[9] != 0, r["lit"])
            if line != last:
                print(r["frame"], "room 0x%08X gs %d menu %d prio %d px %d,%d cam %d,%d left %d pupd %d lit %d" % line)
            last = line
        t.shot(os.path.join(out, "vanilla-%s-%s.png" % (room, side)))
    finally:
        t.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
