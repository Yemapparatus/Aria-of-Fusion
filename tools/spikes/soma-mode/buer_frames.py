#!/usr/bin/env python3
"""soma-mode spike (research only): Buer's wheels and flames as Aria draws them frame by frame (docs/design/
m8-soma-mode.md 40; made from buer.py and ghost_frames.py). The soma-combat lab's image: New as Soma, Buer equipped,
a hand-over to a castle room, R, 80 frames. Per frame every OAM entry but his body's (any tile): tile, palette row,
size, flips, place against his body's entry, a digest of its first cell and once per digest where in the ROM it is
(addresses only); the palette rows' ROM addresses. Writes build/soma-combat/buer-frames/buer_frames.json.

    python3 tools/spikes/soma-mode/buer_frames.py [ARRIVAL]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402
from ghost import string, A_BLUE, A_BLUE_INV  # noqa: E402

DIMS_W = {0: [8, 16, 32, 64], 1: [16, 32, 32, 64], 2: [8, 8, 16, 32]}
DIMS_H = {0: [8, 16, 32, 64], 1: [8, 8, 16, 32], 2: [16, 32, 32, 64]}


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    lab = L.Lab("buer-frames", None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0x11A + i) for i in range(25)]
    soul = names.index("Buer")
    rom = open(L.C.rom("aria"), "rb").read()
    out, where, pals = {"frames": []}, {}, {}
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        t.write(A_BLUE_INV + soul // 2, 8, t.read(A_BLUE_INV + soul // 2, 8) | (1 << (4 * (soul & 1))))
        t.write(A_BLUE, 8, soul)
        t.write(L.A_MP, 16, 80)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        base = {(o["tile"], o["x"], o["y"]) for o in oam_entries(t.mem(0x07000000, 1024))}
        t.keys("R")
        for f in range(80):
            if f == 3:
                t.keys("none")
            t.run(1)
            oam = oam_entries(t.mem(0x07000000, 1024))
            body = [o for o in oam if o["tile"] in (0x390, 0x398) and o["pal"] == 0]
            row = {"f": f}
            if body:
                row["body"] = (body[0]["x"], body[0]["y"], body[0]["i"])
            ents = []
            for o in oam:
                if o in body or (o["tile"], o["x"], o["y"]) in base:
                    continue
                w, h = DIMS_W[o["shape"]][o["size"]], DIMS_H[o["shape"]][o["size"]]
                d = t.mem(0x06010000 + o["tile"] * 32, 32)
                key = hashlib.sha1(d).hexdigest()[:8]
                if key not in where:
                    q = rom.find(d) if any(d) else -1
                    where[key] = "0x%08X" % (0x08000000 + q) if q >= 0 else None
                pb = t.mem(0x05000200 + 32 * o["pal"], 32)
                pk = hashlib.sha1(pb).hexdigest()[:8]
                if pk not in pals:
                    q = rom.find(pb[2:])
                    pals[pk] = {"row": o["pal"], "at": "0x%08X" % (0x08000000 + q - 2) if q >= 0 else None}
                e = {"i": o["i"], "tile": o["tile"], "pal": o["pal"], "w": w, "h": h, "hflip": o["hflip"],
                     "vflip": (o["a1"] >> 13) & 1 if not o["a0"] & 0x100 else None, "cell": key,
                     "mode": (o["a0"] >> 10) & 3}
                if body:
                    e["dx"], e["dy"] = o["x"] - body[0]["x"], o["y"] - body[0]["y"]
                ents.append(e)
            row["oam"] = ents
            out["frames"].append(row)
            if f in (30, 60):
                t.shot(os.path.join(lab.out, "buer-%02d.png" % f))
    finally:
        lab.close()
    out["cells"], out["pals"] = where, pals
    lab.save("buer_frames.json", out)
    for r in out["frames"]:
        print(r["f"], r.get("body"), [(o["tile"], o["pal"], o.get("dx"), o.get("dy"), o["w"], o["h"], o["hflip"],
                                       o["vflip"], o["cell"]) for o in r["oam"]])
    print(where)
    print(pals)


if __name__ == "__main__":
    main()
