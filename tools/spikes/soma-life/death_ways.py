#!/usr/bin/env python3
"""Other ways for Soma to die on the station, looked at (docs/design/m4-soma-life.md 2.3): the room's cold (the room
entry's effect byte poked) and a sprite's projectile (room 21's large sprite shoots at him).

    python3 tools/spikes/soma-life/death_ways.py cold|shot [BASE]

A contact sheet of every 8th frame from the start of the death to game mode 8 goes to build/soma-life/ways-<way>/.
"""
import os
import sys

import sl

WAY = sys.argv[1]
BASE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "vanilla" else None
LIFE = 0x03006180


def main():
    img, info = sl.image("life", BASE)
    out = os.path.join(sl.OUT, "ways-" + WAY + ("-" + BASE if BASE else ""))
    s = sl.Session(img, out)
    t = s.t
    try:
        s.to_fusion(0x0003, 200, 60)
        s.play((("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 40)))
        if WAY == "cold":
            t.write(0x030000A4 + 1, 8, 0x40)
            t.write(0x030000A4 + 0x14, 8, 6)
            t.write(sl.SOMA_HP, 16, 7)
        else:
            t.write(sl.SOMA_HP, 16, 1)
        ids = set()
        for f in range(900):
            t.run(1)
            if WAY == "shot":
                t.write(sl.SPRITES + 0x38 + 4, 16, t.read(sl.F_X, 16) - 320)     # the large sprite kept away
                t.write(sl.SPRITES + 0x38 + 2, 16, t.read(sl.F_Y, 16))
                ids |= set(x["id"] for x in s.sprites())
            if t.read(LIFE + 0x28, 8):
                break
        print("death began after", f, "frames; last hit's damage", t.read(LIFE + 2, 16), "hazard ticks", t.read(LIFE + 0x10, 16),
              "sprite ids seen", sorted(ids), "pose %x" % t.read(sl.POSE, 8))
        shots, cells = [], []
        for f in range(400):
            t.run(1)
            if t.read(sl.F_MODE, 16) == 8:
                break
            n, diff, data = sl.cell_diff(t)
            if diff:
                cells.append((f, n, diff[:4]))
            if f % 8 == 0:
                shots.append(t.pixels())
        sl.sheet(shots, os.path.join(out, "sheet.png"))
        print("frames to game mode 8:", f, "; frames whose cell tiles differ from Aria's page for the frame drawn:", cells[:8])
    finally:
        s.close()


if __name__ == "__main__":
    main()
