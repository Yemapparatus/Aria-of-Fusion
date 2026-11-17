#!/usr/bin/env python3
"""soma-mode spike (research only): Flying Armor's picture as Aria draws it, for drawing it on the station
(docs/design/m8-soma-mode.md 37; made from ghost_frames.py). The soma-combat lab's image: New as Soma, Flying Armor
given and equipped, a hand-over to a castle room; R held 60 frames standing, then let go 10 frames; with FACE=right he
turns right first. Per frame every OAM entry that is not his body (tile >= 0x300) with its offset from his body's top
part, its palette row, flips, a digest of its cells and once per digest where in the ROM its tiles are (addresses
only), and the palette row's ROM address. Screenshots at frames 2, 20, 40. Writes
build/soma-combat/armor-frames[-right]/armor_frames.json.

    python3 tools/spikes/soma-mode/armor_frames.py [ARRIVAL]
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
    right = os.environ.get("FACE") == "right"
    lab = L.Lab("armor-frames" + ("-right" if right else ""), None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0x11A + i) for i in range(25)]
    soul = names.index("Flying Armor")
    rom = open(L.C.rom("aria"), "rb").read()
    out = {"blue_byte": soul, "frames": []}
    where, pals = {}, {}
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        t.write(A_BLUE_INV + soul // 2, 8, t.read(A_BLUE_INV + soul // 2, 8) | (1 << (4 * (soul & 1))))
        t.write(A_BLUE, 8, soul)
        t.write(L.A_MP, 16, 80)
        t.keys("LEFT")
        t.run(40)
        if right:
            t.keys("RIGHT")
            t.run(2)
        t.keys("none")
        t.run(30)
        t.keys("R")
        for f in range(70):
            if f == 60:
                t.keys("none")
            t.run(1)
            r = lab.aria_row()
            oam = oam_entries(t.mem(0x07000000, 1024))
            body = [o for o in oam if o["tile"] in (0x390, 0x398) and o["pal"] == 0]
            row = {"f": f, "mp": r["mp"]}
            if body:
                row["body"] = (body[0]["x"], body[0]["y"], body[0]["hflip"], body[0]["i"])
            ents = []
            for o in oam:
                if o in body or o["tile"] < 0x300:
                    continue
                w, h = DIMS_W[o["shape"]][o["size"]], DIMS_H[o["shape"]][o["size"]]
                cells = b"".join(t.mem(0x06010000 + (o["tile"] + 32 * rr + cc) * 32, 32)
                                 for rr in range(h // 8) for cc in range(w // 8))
                key = hashlib.sha1(cells).hexdigest()[:10]
                if key not in where:
                    tl = []
                    for k in range(0, len(cells), 32):
                        d = cells[k:k + 32]
                        q = rom.find(d) if any(d) else -1
                        tl.append("0x%08X" % (0x08000000 + q) if q >= 0 else ("blank" if not any(d) else None))
                    where[key] = {"w": w, "h": h, "tile": o["tile"], "tiles": tl}
                pb = t.mem(0x05000200 + 32 * o["pal"], 32)
                pk = hashlib.sha1(pb).hexdigest()[:8]
                if pk not in pals:
                    q = rom.find(pb[2:])
                    pals[pk] = {"row": o["pal"], "at": "0x%08X" % (0x08000000 + q - 2) if q >= 0 else None}
                e = {"i": o["i"], "tile": o["tile"], "pal": o["pal"], "cells": key, "w": w, "h": h, "hflip": o["hflip"],
                     "vflip": (o["a1"] >> 13) & 1 if not o["a0"] & 0x100 else None, "aff": bool(o["a0"] & 0x100),
                     "prio": o["prio"], "mode": (o["a0"] >> 10) & 3}
                if body:
                    e["dx"], e["dy"] = o["x"] - body[0]["x"], o["y"] - body[0]["y"]
                ents.append(e)
            row["oam"] = ents
            out["frames"].append(row)
            if f in (2, 20, 40):
                t.shot(os.path.join(lab.out, "armor-%02d.png" % f))
    finally:
        lab.close()
    out["cells"], out["pals"] = where, pals
    lab.save("armor_frames.json", out)
    for r in out["frames"]:
        print(r["f"], r["mp"], r.get("body"), [(o["tile"], o["pal"], o.get("dx"), o.get("dy"), o["w"], o["h"],
                                                o["hflip"], o["vflip"], o["cells"], o["mode"]) for o in r["oam"]])
    for k, v in where.items():
        print(k, v)
    print(pals)


if __name__ == "__main__":
    main()
