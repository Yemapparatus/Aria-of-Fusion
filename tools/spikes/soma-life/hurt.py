#!/usr/bin/env python3
"""A hit on Soma on the station, frame by frame (docs/design/m4-soma-life.md 3 and 4).

    python3 tools/spikes/soma-life/hurt.py [TAG] [BASE] [HP]

Save room arrival, left hatch, next room (room 21); sprite slot 1 (a real enemy of that room) is moved onto him. Logged
every frame for 120 frames: his HP, Samus's energy, the knock counter, Aria animation and frame drawn, his x and y,
Fusion's invincibility timer. A contact sheet of enlarged crops around him goes to build/soma-life/hurt-<TAG>/.
"""
import json
import os
import sys

import sl

TAG = sys.argv[1] if len(sys.argv) > 1 else "x"
BASE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "vanilla" else None
HP = int(sys.argv[3]) if len(sys.argv) > 3 else 200


def main():
    img, info = sl.image("life", BASE)
    out = os.path.join(sl.OUT, "hurt-" + TAG)
    s = sl.Session(img, out)
    t = s.t
    rows, crops = [], []
    try:
        s.to_fusion(0x0003, HP, 60)
        s.play((("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 40)))
        e0 = bytes(t.mem(sl.G_EQUIPMENT, 16))
        print("sprites", s.sprites())
        t.write(sl.SPRITES + 0x38 + 4, 16, t.read(sl.F_X, 16))
        t.write(sl.SPRITES + 0x38 + 2, 16, t.read(sl.F_Y, 16) + 1)
        for f in range(120):
            t.run(1)
            a = bytes(t.mem(0x03006070, 4))
            rows.append({"f": f, "hp": t.read(sl.SOMA_HP, 16), "energy": t.read(sl.G_EQUIPMENT, 16),
                         "knock": t.read(sl.SOMA + 3, 8), "anim": a[0], "frame": a[3], "x": t.read(sl.F_X, 16),
                         "y": t.read(sl.F_Y, 16), "inv": t.read(sl.INVINC, 8), "pose": t.read(sl.POSE, 8),
                         "lastDmg": t.read(sl.SOMA + 0x36, 16)})
            if f % 3 == 0 and f < 90:
                px = t.pixels()
                body = [e for e in sl.oam_on_screen(t) if e[3] == 0 and e[6] == 64]
                if body:
                    crops.append(sl.crop(px, body[0][2] - 24, body[0][1] - 8, 112, 80, 2))
        sl.sheet(crops, os.path.join(out, "sheet.png"), cols=6)
        print("equipment unchanged", bytes(t.mem(sl.G_EQUIPMENT, 16)) == e0)
    finally:
        s.close()
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    prev = None
    for r in rows:
        key = (r["hp"], r["energy"], r["anim"], r["frame"], r["pose"], r["knock"] > 0)
        if key != prev:
            print(r)
            prev = key


if __name__ == "__main__":
    main()
