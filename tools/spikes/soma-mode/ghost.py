#!/usr/bin/env python3
"""soma-mode spike (research only): the Giant Ghost soul (blue) as Aria runs it, for the station's Screw Attack
blocks (docs/design/m8-soma-mode.md 26; made from buer.py). The soma-combat lab's image: New as Soma, Giant Ghost given and equipped in his player
block, a hand-over to a castle room, R (on), 150 frames, R (off), 40 frames; per frame the entities of slots 1-16
(update pointer, position relative to him), MP; the soul's OAM tiles and palette found in the ROM (addresses only);
the soul's 12-byte record in Aria's blue soul table (0x080E192C) printed as numbers. Writes
build/soma-combat/ghost/ghost.json.

    python3 tools/spikes/soma-mode/ghost.py [ARRIVAL]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402

STRINGS, BLUE_SOULS = 0x08506B38, 0x080E192C
A_BLUE, A_BLUE_INV = L.ARIA_PLAYER + 0x0E, L.ARIA_PLAYER + 0xF8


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
    lab = L.Lab("ghost", None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0x11A + i) for i in range(25)]
    buer = names.index("Giant Ghost")
    rec = img[BLUE_SOULS + lab.delta - 0x08000000 + 12 * buer:][:12]
    out = {"blue_byte": buer, "record": list(rec), "track": []}
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        t.write(A_BLUE_INV + buer // 2, 8, t.read(A_BLUE_INV + buer // 2, 8) | (1 << (4 * (buer & 1))))
        t.write(A_BLUE, 8, buer)
        t.write(L.A_MP, 16, 80)
        t.keys("LEFT")                     # away from the boundary end the arrival stands at
        t.run(40)
        t.keys("none")
        t.run(30)
        before = {e[0] for e in lab.aria_row()["ents"]}
        t.keys("R")
        for f in range(200):
            if f in (3, 153):
                t.keys("none")
            if f == 150:
                t.keys("R")
            t.run(1)
            r = lab.aria_row()
            new = [e for e in r["ents"] if e[0] not in before]
            row = {"f": f, "x": r["x"], "y": r["y"], "mp": r["mp"], "anim": r["anim"], "ents": new}
            for e in new:
                b = t.mem(L.ENT + e[0] * 0x84, 0x84)
                rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0
                row.setdefault("full", []).append({"slot": e[0], "upd": e[1], "dx": round(rd(0x40) - r["x"], 2),
                                                   "dy": round(rd(0x44) - r["y"], 2), "ang": b[0x2C] | b[0x2D] << 8,
                                                   "rad": int.from_bytes(b[0x30:0x34], "little", signed=True),
                                                   "c20": b[0x20], "c22": b[0x22] | b[0x23] << 8})
            out["track"].append(row)
            if f in (10, 40, 160):
                t.shot(os.path.join(lab.out, "ghost-%03d.png" % f))
            row["oam"] = [o for o in oam_entries(t.mem(0x07000000, 1024)) if o["tile"] >= 0x300]
            if f == 40 and row["oam"]:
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
    lab.save("ghost.json", out)
    print("gfx:", [(g["oam"]["tile"], g["oam"]["pal"], g["oam"]["shape"], g["oam"]["size"], g["oam"]["x"], g["oam"]["y"],
                    g["tiles"][:4], g["pal_at"]) for g in out.get("gfx", [])])
    print("Giant Ghost: blue byte %d, record %r" % (buer, out["record"]))
    for r in out["track"][:200:3]:
        print(r["f"], "soma (%.1f, %.1f) mp %d" % (r["x"], r["y"], r["mp"]),
              [(e["slot"], e["upd"][-5:], e["dx"], e["dy"], e["ang"], e["rad"], e["c20"], e["c22"])
               for e in r.get("full", [])])


if __name__ == "__main__":
    main()
