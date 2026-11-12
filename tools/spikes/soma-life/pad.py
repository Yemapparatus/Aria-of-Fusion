#!/usr/bin/env python3
"""A recharge pad under Soma (docs/design/m4-soma-life.md 6). No recharge room was located from an arrival in the time
of this stage, so the save room's save pad is turned into a recharge pad by rewriting its sprite id (the pad's own AI,
Fusion's code, then runs with the save pad's picture): a stand-in, said as such in the document.

    python3 tools/spikes/soma-life/pad.py [BASE] [PAD_ID]      (40 energy, 41 ammunition, 42 both)
"""
import os
import sys

import sl

BASE = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "vanilla" else None
PAD = int(sys.argv[2]) if len(sys.argv) > 2 else 42


def main():
    img, info = sl.image("life", BASE)
    out = os.path.join(sl.OUT, "pad" + ("-" + BASE if BASE else ""))
    s = sl.Session(img, out)
    t = s.t
    try:
        s.to_fusion(0x0003, 100, 10)
        sp = s.sprites()
        print("save room sprites", [(x["slot"], x["id"], x["x"], x["y"], hex(x["pose"])) for x in sp])
        pads = [x for x in sp if x["id"] == 31]
        if not pads:
            print("no save pad (id 31) here")
            return
        a = sl.SPRITES + pads[0]["slot"] * 0x38
        t.write(a + 0x1D, 8, PAD)
        t.write(a + 0x24, 8, 0)
        e0 = bytes(t.mem(sl.G_EQUIPMENT, 16))
        seq = [("none", 40), ("RIGHT", 60), ("none", 20), ("A", 10), ("RIGHT+A", 3), ("A", 5), ("none", 10)]
        s.play(seq)
        shots = []
        for i in range(24):
            t.run(15)
            b = bytes(t.mem(0x03006180, 12))
            print(i, "hp/mp", t.read(sl.SOMA_HP, 16), t.read(sl.SOMA_MP, 16), "refills", b[7], "pose %x" % t.read(sl.POSE, 8),
                  "ride", t.read(sl.SOMA + 0x26, 8), "pad pose %x" % t.read(a + 0x24, 8), "soma", t.read(sl.F_X, 16), t.read(sl.F_Y, 16),
                  "eq same", bytes(t.mem(sl.G_EQUIPMENT, 16)) == e0)
            if i % 4 == 0:
                shots.append(t.pixels())
        sl.sheet(shots, os.path.join(out, "sheet.png"), cols=3)
    finally:
        s.close()


if __name__ == "__main__":
    main()
