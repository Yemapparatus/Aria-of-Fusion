#!/usr/bin/env python3
"""f-castle-speed spike: two cm_walks.py traces side by side, walk by walk (Aria frame rises, room x, pose, x speed,
Fusion x, +0xA074, slot 0's state), only the walks named.

    python3 tools/spikes/f-castle-speed/cm_diff.py OUT_A OUT_B WALK [WALK...]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "f-castle-speed"))
a = json.load(open(os.path.join(OUT, sys.argv[1], "walks.json")))["walks"]
b = json.load(open(os.path.join(OUT, sys.argv[2], "walks.json")))["walks"]
for w in map(int, sys.argv[3:]):
    print("walk", w, a[w]["keys"], a[w]["dx"], b[w]["dx"])
    fa, fb = a[w]["rows"][0][0], b[w]["rows"][0][0]
    for ra, rb in zip(a[w]["rows"], b[w]["rows"]):
        print("  A f+%2d x%4d pose%3d vx%6d a074 %02X st %02X | B f+%2d x%4d pose%3d vx%6d a074 %02X st %02X" % (
            ra[0] - fa, ra[1], ra[2], (ra[3] ^ 0x8000) - 0x8000, ra[5], ra[6],
            rb[0] - fb, rb[1], rb[2], (rb[3] ^ 0x8000) - 0x8000, rb[5], rb[6]))
