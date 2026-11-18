#!/usr/bin/env python3
"""Lane W, W2: how far from the save room's left hatch is he when soma-life's walk swings at it, and does the box reach
it? Per frame of the swing: his x, the box, the clipdata calls, the room.
    python3 tools/spikes/soma-weapons-swing/hatch.py [--left N] [--weapon W]"""
import argparse, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
ap = argparse.ArgumentParser()
ap.add_argument("--left", type=int, default=3)
ap.add_argument("--weapon", type=int, default=0)
a = ap.parse_args()
lab = L.Lab("w2-hatch", None, variant="lab-w2")
t = lab.t
try:
    lab.new_soma()
    def edit(b):
        b[0x0C] = a.weapon
    print(lab.to_station(0x0003, edit))
    so = t.mem(0x03006000, 0x10)
    print("arrival x", struct.unpack_from("<i", so, 4)[0] >> 8, "room", t.read(0x0300002D, 8) if False else "")
    t.keys("LEFT"); t.run(a.left); t.keys("none"); t.run(10)
    so = t.mem(0x03006000, 0x10)
    x = struct.unpack_from("<i", so, 4)[0] >> 8
    print("before the swing x", x, "px", x / 4)
    # the clipdata row at his chest to the left: first solid column
    t.keys("B")
    for f in range(30):
        if f == 4:
            t.keys("none")
        t.run(1)
        ws = t.mem(0x03006588, 0x14)
        w = t.mem(0x03006040, 0x30)
        if ws[0]:
            l, r, tp, b = struct.unpack_from("<hhhh", ws, 4)
            print(" f", f, "box x", l, r, "(", (x - l) / 4, "px back to", (x - r) / 4, ")", "caa calls", w[0x28])
    t.keys("none"); t.run(60)
    t.keys("LEFT"); t.run(118); t.keys("none"); t.run(40)
    t.shot(os.path.join(lab.out, "after.png"))
finally:
    lab.close()
