#!/usr/bin/env python3
"""soma-combat lab: the Winged Skeleton soul (the spear a new Soma throws with UP+B) as Aria runs it: the projectile
entity's 16.16 position and velocity per frame, the 16 tiles of its 32x32 OAM cell and where each is found in the
user's ROM (addresses only), its palette row and where that is found; then, on the station, which OBJ tiles are
empty while Soma plays (candidates for his soul's tiles).
    python3 tools/spikes/soma-combat/spear.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
import lab as L  # noqa: E402
from aria_dump import oam_entries  # noqa: E402


def main():
    lab = L.Lab("spear", None, variant="lab-spear")
    rom = open(L.C.rom("aria"), "rb").read()
    t, out = lab.t, {"track": []}
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(20)
        t.keys("UP+B")
        for f in range(70):
            if f == 2:
                t.keys("none")
            t.run(1)
            e = t.mem(L.ENT + 2 * 0x84, 0x84)
            p = t.mem(L.ENT, 0x84)
            rd = lambda b, o: int.from_bytes(b[o:o + 4], "little", signed=True)
            oam = [x for x in oam_entries(t.mem(0x07000000, 1024)) if 0x300 <= x["tile"] < 0x390]
            out["track"].append({"f": f, "upd": "%08X" % (rd(e, 0) & 0xFFFFFFFF), "x": rd(e, 0x40), "y": rd(e, 0x44),
                                 "vx": rd(e, 0x48), "vy": rd(e, 0x4C), "ax": rd(e, 0x50), "ay": rd(e, 0x54),
                                 "px": rd(p, 0x40), "py": rd(p, 0x44), "oam": oam, "e": e.hex()})
            if f == 6:
                o = oam[0]
                tiles, pal = [], o["pal"]
                for r in range(4):
                    for c in range(4):
                        tl = o["tile"] + 32 * r + c
                        d = t.mem(0x06010000 + tl * 32, 32)
                        q = rom.find(d) if any(d) else -1
                        tiles.append((hex(tl), any(d), "0x%08X" % (0x08000000 + q) if q >= 0 else None))
                out["tiles"] = tiles
                pb = t.mem(0x05000200 + 32 * pal, 32)
                q = rom.find(pb)
                out["pal_row"], out["pal_at"] = pal, ("0x%08X" % (0x08000000 + q) if q >= 0 else None)
                t.shot(os.path.join(lab.out, "aria-spear.png"))
        out["station"] = lab.to_station(0x0001)
        t.keys("RIGHT")
        t.run(40)
        t.keys("none")
        t.run(10)
        v = t.mem(0x06010000, 0x8000)
        out["blank_tiles"] = [i for i in range(0x400) if not any(v[i * 32:i * 32 + 32])]
        o = [x for x in oam_entries(t.mem(0x07000000, 1024))]
        out["fusion_oam_tiles"] = sorted({(x["tile"], x["shape"], x["size"], x["pal"]) for x in o})
        out["fusion_objpal_rows_blank"] = [r for r in range(16) if not any(t.mem(0x05000200 + 32 * r, 32))]
    finally:
        lab.close()
    lab.save("spear.json", out)
    for r in out["track"][:40]:
        print(r["f"], r["upd"], "x %.3f y %.3f vx %.4f vy %.4f ax %.4f ay %.4f rel (%.2f, %.2f)" % (
            r["x"] / 65536, r["y"] / 65536, r["vx"] / 65536, r["vy"] / 65536, r["ax"] / 65536, r["ay"] / 65536,
            (r["x"] - r["px"]) / 65536, (r["y"] - r["py"]) / 65536),
              [(hex(o["tile"]), o["x"], o["y"], o["hflip"], o["pal"]) for o in r["oam"]])
    print(out["tiles"])
    print(out["pal_row"], out["pal_at"])
    b = out["blank_tiles"]
    runs, s = [], None
    for i in range(0x401):
        if i in b and s is None:
            s = i
        elif i not in b and s is not None:
            runs.append((hex(s), hex(i - 1)))
            s = None
    print("blank OBJ tile runs on the station:", runs)
    print(out["fusion_oam_tiles"], out["fusion_objpal_rows_blank"])


if __name__ == "__main__":
    main()
