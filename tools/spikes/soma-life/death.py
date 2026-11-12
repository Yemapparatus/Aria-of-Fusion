#!/usr/bin/env python3
"""Soma's death on the station, frame by frame (docs/design/m4-soma-life.md 2).

    python3 tools/spikes/soma-life/death.py [TAG] [BASE]

From the save room arrival he opens the left hatch and walks into the next room (as soma-visitor step E); his HP is
set to 1 and sprite slot 1 is moved onto him. Every second frame from the hit to game mode 8 is kept, with the pose,
the OAM entries in use and OBJ palette row 0; contact sheets go to build/soma-life/death-<TAG>/.
"""
import json
import os
import sys

import sl

TAG = sys.argv[1] if len(sys.argv) > 1 else "x"
BASE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "vanilla" else None


def main():
    img, info = sl.image("life", BASE)
    out = os.path.join(sl.OUT, "death-" + TAG)
    s = sl.Session(img, out)
    t = s.t
    rows, frames = [], []
    try:
        s.to_fusion(0x0003, 200, 60)
        s.play((("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10)))
        print("sprites", s.sprites())
        t.write(sl.SOMA_HP, 16, 1)
        t.run(1)
        t.write(sl.SPRITES + 0x38 + 4, 16, t.read(sl.F_X, 16))
        t.write(sl.SPRITES + 0x38 + 2, 16, t.read(sl.F_Y, 16) + 1)
        for f in range(420):
            t.run(1)
            mode = t.read(sl.F_MODE, 16)
            oam = bytes(t.mem(0x07000000, 128 * 8))
            used = [i for i in range(128) if not (oam[i * 8 + 1] & 2 and not oam[i * 8 + 1] & 1)]
            row = {"f": f, "mode": mode, "pose": t.read(sl.POSE, 8), "hp": t.read(sl.SOMA_HP, 16),
                   "oam_used": used[:12], "n": len(used), "counter": t.read(sl.SAMUS + 0x0F, 8),
                   "x": t.read(sl.F_X, 16), "y": t.read(sl.F_Y, 16), "energy": t.read(sl.G_EQUIPMENT, 16),
                   "dispcnt": t.read(0x04000000, 16), "anim": t.read(0x03006070, 8), "aframe": t.read(0x03006073, 8)}
            rows.append(row)
            if f % 4 == 0 and f < 400:
                frames.append(t.pixels())
            if mode == 8:
                break
        for i in range(0, len(frames), 30):
            sl.sheet(frames[i:i + 30], os.path.join(out, "sheet-%d.png" % (i // 30)))
        t.run(40)
        t.shot(os.path.join(out, "after.png"))
    finally:
        s.close()
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f, indent=0)
    for r in rows[::8]:
        print(r)
    print("frames", len(rows), "sheets", (len(frames) + 29) // 30)


if __name__ == "__main__":
    main()
