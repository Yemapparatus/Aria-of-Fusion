#!/usr/bin/env python3
"""Print a castle room's collision grid as text, for planning key sequences (docs/design/m4-survey-castle.md).

    python3 tools/spikes/demo-survey-castle/roommap.py SS-RR [SS-RR ...]

One character per 8 px cell, two rows of cells per line (the upper cell decides unless the lower is solid):
'#' solid, '/' slope, '=' one-way top, '~' water, '.' free. A ruler marks every 64 px. Doors are listed with their
edge and screen cell. Reads the user's vanilla Aria ROM; prints a picture of collision classes only, no ROM bytes.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import castle_graph as CG  # noqa: E402


def ch(b):
    if (b >> 4) >= 4:
        return "/"
    if b & 2:
        return "#"
    if b & 1:
        return "="
    if b & 8:
        return "~"
    return "."


def main(argv):
    C = CG.Castle("soma-new")
    for nm in argv[1:]:
        key = tuple(int(v) for v in nm.split("-"))
        W, H, g = C.grid(key)
        print("room %s %dx%d (%d x %d px)  %s" % (nm, W, H, W * 256, H * 256, C.objects(key)))
        for d in C.doors(key):
            print("  door %d %s cell %s -> %s" % (d["index"], C.side(key, d), d["cell"], CG.NAME(C.by_ptr.get(d["dest"], (99, 99)))))
        print("      " + "".join("|%-7d" % (x * 64) for x in range(W * 4)))
        for y in range(0, H * 32):
            print("%5d %s" % (y * 8, "".join(ch(b) for b in g[y])))


if __name__ == "__main__":
    main(sys.argv)
