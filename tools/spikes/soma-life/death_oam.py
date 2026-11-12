#!/usr/bin/env python3
"""Soma's death: which OAM entries are on screen in the black phase (docs/design/m4-soma-life.md 2).

    python3 tools/spikes/soma-life/death_oam.py [TAG] [BASE] [FRAME]
"""
import os
import sys

import sl

TAG = sys.argv[1] if len(sys.argv) > 1 else "x"
BASE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "vanilla" else None
AT = int(sys.argv[3]) if len(sys.argv) > 3 else 60


def oam_on_screen(t):
    oam = bytes(t.mem(0x07000000, 128 * 8))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 >> 8) & 3 == 2:
            continue                        # hidden
        y, x = a0 & 0xFF, a1 & 0x1FF
        if y >= 160 and y < 192:
            continue
        if x >= 240 and x < 448:
            continue
        out.append((i, "y=%d x=%d tile=0x%X pal=%d prio=%d shape=%d size=%d" % (
            y, x, a2 & 0x3FF, a2 >> 12, (a2 >> 10) & 3, a0 >> 14, a1 >> 14)))
    return out


def main():
    img, info = sl.image("life", BASE)
    out = os.path.join(sl.OUT, "death-" + TAG)
    s = sl.Session(img, out)
    t = s.t
    try:
        s.to_fusion(0x0003, 200, 60)
        s.play((("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10)))
        t.write(sl.SOMA_HP, 16, 1)
        t.run(1)
        t.write(sl.SPRITES + 0x38 + 4, 16, t.read(sl.F_X, 16))
        t.write(sl.SPRITES + 0x38 + 2, 16, t.read(sl.F_Y, 16) + 1)
        t.run(AT)
        t.shot(os.path.join(out, "at-%d.png" % AT))
        for e in oam_on_screen(t):
            print(e)
        print("pose 0x%X mode %d nextslot %d" % (t.read(sl.POSE, 8), t.read(sl.F_MODE, 16), t.read(0x030011EE, 8)))
        print("soma x,y", t.read(sl.F_X, 16), t.read(sl.F_Y, 16), "bg1", t.read(0x03001228, 16), t.read(0x0300122A, 16))
    finally:
        s.close()


if __name__ == "__main__":
    main()
