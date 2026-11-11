#!/usr/bin/env python3
"""Door-table and area-connection diff between the vanilla Fusion ROM and another Fusion ROM (MARS base, a MARS
seed). Prints area, door index, room and which fields differ; numbers only.

    python3 tools/spikes/mars-bounds/door_diff.py build/mars-bounds/mars.gba
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bounds  # noqa: E402

FIELDS = ["type", "room", "xStart", "xEnd", "yStart", "yEnd", "dstDoor", "xExit", "yExit"]


def main(argv):
    v = bounds.verify_roms.verified_rom("fusion")
    r = open(argv[0], "rb").read()
    n = 0
    for a in range(7):
        dv, dm = bounds.doors(v, a), bounds.doors(r, a)
        if len(dv) != len(dm):
            print("area %d: %d doors vanilla, %d now" % (a, len(dv), len(dm)))
        for i, (x, y) in enumerate(zip(dv, dm)):
            if x != y:
                n += 1
                print("area %d door %3d room %3d: %s" % (a, i, x[1], ", ".join(
                    "%s %s->%s" % (FIELDS[k], x[k], y[k]) for k in range(9) if x[k] != y[k])))
    _, cv, _ = bounds.conns(v)
    _, cm, term = bounds.conns(r)
    print("doors changed:", n)
    print("area connections: vanilla %d, now %d (terminated within 64: %s)" % (len(cv), len(cm), term))
    for i, (x, y) in enumerate(zip(cv, cm)):
        if x != y:
            print("  conn %2d: %s -> %s" % (i, list(x), list(y)))
    for i in range(len(cv), min(len(cm), len(cv) + 8)):
        print("  conn %2d (new): %s" % (i, list(cm[i])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
