#!/usr/bin/env python3
"""Scratch runs for Soma's life on the station (docs/design/m4-soma-life.md): an X absorbed, the room's own damage,
a tank touched. Each prints what it measured; screenshots go to build/soma-life/explore-<what>/.

    python3 tools/spikes/soma-life/explore.py x|hazard|tank [BASE]
"""
import os
import sys

import sl

WHAT = sys.argv[1]
BASE = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "vanilla" else None
LIFE = 0x03006180
ROOM_ENTRY = 0x030000A4


def life(t):
    b = bytes(t.mem(LIFE, 0x2C))
    return {"lastRaw": b[2] | b[3] << 8, "lastCost": b[4] | b[5] << 8, "hits": b[6], "refills": b[7],
            "hpGain": b[8] | b[9] << 8, "mpGain": b[10] | b[11] << 8, "hazard": b[12], "ticks": b[16] | b[17] << 8,
            "kitInit": b[18], "kitStores": b[19], "dead": b[0x28]}


def vit(t):
    return t.read(sl.SOMA_HP, 16), t.read(sl.SOMA_MP, 16), bytes(t.mem(sl.G_EQUIPMENT, 16)).hex()


def main():
    img, info = sl.image("life", BASE)
    out = os.path.join(sl.OUT, "explore-" + WHAT + ("-" + BASE if BASE else ""))
    s = sl.Session(img, out)
    t = s.t
    try:
        s.to_fusion(0x0003, 100, 10)
        s.play((("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 40)))
        print("start", vit(t), life(t), "room", t.read(0x0300002D, 8))
        if WHAT == "x":
            sp = [x for x in s.sprites() if x["slot"] == 1][0]
            print("enemy", sp)
            # put him beside the enemy, facing it; its health 1; swing
            t.write(sl.SPRITES + 0x38 + 0x14, 16, 1)
            t.write(sl.SPRITES + 0x38 + 4, 16, t.read(sl.F_X, 16) - 100)
            t.write(sl.SPRITES + 0x38 + 2, 16, t.read(sl.F_Y, 16))
            t.write(sl.INVINC, 8, 200)
            for i in range(6):
                s.play((("B", 4), ("none", 40)))
                print(i, "sprites", [(x["slot"], x["id"], x["health"], x["x"], x["y"], x["samusCollision"]) for x in s.sprites()], vit(t)[:2], life(t)["refills"])
            t.shot(os.path.join(out, "x-1.png"))
            for i in range(12):
                t.run(30)
                print(i, "sprites", [(x["slot"], x["id"], x["x"], x["y"], x["samusCollision"], x["pose"]) for x in s.sprites()], vit(t), life(t))
            t.shot(os.path.join(out, "x-2.png"))
        elif WHAT == "hazard":
            e = bytes(t.mem(ROOM_ENTRY, 0x1C))
            print("room entry bg0Prop", e[1], "damagingEffect", e[0x14], "effectY", t.read(0x03000044, 16))
            for eff, name in ((3, "heat"), (6, "cold"), (5, "cold-knock")):
                t.write(sl.SOMA_HP, 16, 100)
                if e[1] == 0:
                    t.write(ROOM_ENTRY + 1, 8, 0x40)
                t.write(ROOM_ENTRY + 0x14, 8, eff)
                h0 = t.read(sl.SOMA_HP, 16)
                t.run(100)
                print(name, "HP", h0, "->", t.read(sl.SOMA_HP, 16), life(t), "energy", t.read(sl.G_EQUIPMENT, 16), "x", t.read(sl.F_X, 16))
                t.shot(os.path.join(out, "hazard-%s.png" % name))
            t.write(ROOM_ENTRY + 0x14, 8, 6)
            t.write(sl.SOMA_HP, 16, 5)
            for f in range(400):
                t.run(1)
                if t.read(sl.F_MODE, 16) == 8:
                    break
            print("death by cold: mode 8 after", f, "frames", life(t), "pose %x" % t.read(sl.POSE, 8))
        elif WHAT == "tank":
            bgd = bytes(t.mem(0x03000084, 0x20))
            pclip = int.from_bytes(bgd[0x18:0x1C], "little")
            w = int.from_bytes(bgd[0x1C:0x1E], "little")
            pbeh = t.read(0x03004DDC + 8, 32)
            beh = bytes(t.mem(pbeh, 0x200))
            vals = {}
            for v in range(0x100):
                vals.setdefault(beh[2 * v] | beh[2 * v + 1] << 8, v)
            print("clip w", w, "behaviours with a clip value:", {hex(k): hex(v) for k, v in sorted(vals.items()) if 0x20 <= k <= 0x35})
            target = int(os.environ.get("TANK_BEH", "0x28"), 0)
            v = vals.get(target)
            x, y = t.read(sl.F_X, 16), t.read(sl.F_Y, 16)
            bx, by = (x >> 6) - 2, (y >> 6)
            print("soma block", x >> 6, y >> 6, "tank value", v, "at", bx, by)
            t.write(pclip + 2 * (by * w + bx), 16, v)
            e0 = vit(t)
            t.keys("LEFT")
            for f in range(60):
                t.run(1)
                if vit(t)[2] != e0[2]:
                    print("gEquipment changed at frame", f)
                    break
            t.keys("none")
            t.shot(os.path.join(out, "tank-0.png"))
            t.run(120)
            t.shot(os.path.join(out, "tank-1.png"))
            print("after", vit(t), life(t), "mode", t.read(sl.F_MODE, 16), "permanent", bytes(t.mem(0x0300003B, 3)).hex())
            for k in ("A", "none", "A", "none"):
                t.keys(k)
                t.run(60)
            t.shot(os.path.join(out, "tank-2.png"))
            print("later", vit(t), "hud box", t.read(0x03006130, 8), "pose %x" % t.read(sl.POSE, 8))
    finally:
        s.close()


if __name__ == "__main__":
    main()
