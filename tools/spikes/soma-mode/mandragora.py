#!/usr/bin/env python3
"""soma-mode spike (research only): the Mandragora soul (red) as Aria runs it, for the station's Power Bomb blocks
(docs/design/m8-soma-mode.md 25). Made from slime.py: the entity's state byte (+0xA) per frame is recorded too. The soma-combat lab's image (hero units, hero-probe): New as Soma, Slime given and
equipped in his player block, a hand-over to a castle room, UP+B; per frame the entities of slots 1-16 (update
pointer, 16.16 position and velocity), his own position, MP; pictures. Also the soul's record in Aria's red soul
table (cost, how many at once, damage multiplier) and its name, read from the image. Writes
build/soma-combat/slime/slime.json (positions and pointers only, no ROM bytes).

    python3 tools/spikes/soma-mode/slime.py [ARRIVAL]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402

STRINGS, RED_SOULS = 0x08506B38, 0x080E1598


def string(img, delta, sid):
    q = int.from_bytes(img[STRINGS + delta - 0x08000000 + 4 * sid:][:4], "little") - 0x08000000
    q += 2 if img[q] == 1 else 0
    out = ""
    while 0x20 <= img[q] < 0x7F and len(out) < 40:
        out += chr(img[q])
        q += 1
    return out


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    lab = L.Lab("mandragora", None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    slime = names.index("Mandragora")
    rec = img[RED_SOULS + lab.delta - 0x08000000 + 16 * (slime + 1):][:16]
    out = {"red_index": slime, "byte": slime + 1, "cost": int.from_bytes(rec[6:8], "little"), "max": rec[8],
           "mult": int.from_bytes(rec[0xA:0xC], "little"), "track": []}
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        lab.equip(red=slime + 1)
        t.write(L.A_MP + 4, 16, 200)          # its cost (110) is over a new Soma's 80: maximum and MP 200
        t.write(L.A_MP, 16, 200)
        t.keys("LEFT")                     # away from the boundary end the arrival stands at
        t.run(40)
        t.keys("none")
        t.run(30)
        before = {e[0] for e in lab.aria_row()["ents"]}
        t.keys("UP+B")
        for f in range(160):
            if f == 3:
                t.keys("none")
            t.run(1)
            r = lab.aria_row()
            new = [e for e in r["ents"] if e[0] not in before]
            row = {"f": f, "x": r["x"], "y": r["y"], "mp": r["mp"], "anim": r["anim"], "ents": new}
            for e in new:
                b = t.mem(L.ENT + e[0] * 0x84, 0x84)
                rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0
                row.setdefault("full", []).append({"slot": e[0], "upd": e[1], "st": b[0xA], "x": rd(0x40), "y": rd(0x44),
                                                   "vx": rd(0x48), "vy": rd(0x4C), "ax": rd(0x50), "ay": rd(0x54)})
            out["track"].append(row)
            if f in (4, 20, 40, 60):
                t.shot(os.path.join(lab.out, "mandragora-%02d.png" % f))
            row["oam"] = [o for o in oam_entries(t.mem(0x07000000, 1024)) if o["tile"] >= 0x300]
            if f == 6 and row["oam"]:
                rom = open(L.C.rom("aria"), "rb").read()
                found = []
                for o in row["oam"]:
                    w = {0: [8, 16, 32, 64], 1: [16, 32, 32, 64], 2: [8, 8, 16, 32]}[o["shape"]][o["size"]]
                    h = {0: [8, 16, 32, 64], 1: [8, 8, 16, 32], 2: [16, 32, 32, 64]}[o["shape"]][o["size"]]
                    tl = []
                    for r_ in range(h // 8):
                        for c_ in range(w // 8):
                            d = t.mem(0x06010000 + (o["tile"] + 32 * r_ + c_) * 32, 32)
                            q = rom.find(d) if any(d) else -1
                            tl.append("0x%08X" % (0x08000000 + q) if q >= 0 else (None if any(d) else "blank"))
                    pb = t.mem(0x05000200 + 32 * o["pal"], 32)
                    q = rom.find(pb)
                    found.append({"oam": o, "w": w, "h": h, "tiles": tl,
                                  "pal_at": "0x%08X" % (0x08000000 + q) if q >= 0 else None})
                out["gfx"] = found
    finally:
        lab.close()
    lab.save("mandragora.json", out)
    print("gfx:", out.get("gfx"))
    print("Mandragora: red index %d, cost %d, at once %d, multiplier %d" % (slime, out["cost"], out["max"], out["mult"]))
    for r in out["track"][:160:4]:
        print(r["f"], "soma (%.1f, %.1f) mp %d anim %r" % (r["x"], r["y"], r["mp"], r["anim"]),
              [(e["slot"], e["upd"], e["st"], "%.2f %.2f v %.3f %.3f a %.4f %.4f" % (e["x"], e["y"], e["vx"], e["vy"], e["ax"],
                                                                              e["ay"])) for e in r.get("full", [])])


if __name__ == "__main__":
    main()
