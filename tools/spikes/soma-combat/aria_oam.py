#!/usr/bin/env python3
"""soma-combat lab: what Aria draws for a thrown soul and for the knife's swings (standing, in the air, crouched).
Per frame: the OAM entries above tile 0x300 (Soma's body block is 0x390; the weapon block 0x310-0x37F), each relative to
the body's first part; for tiles not seen before, where their 32 bytes are found in the user's Aria ROM (an address
only: no ROM bytes are written anywhere). Also OBJ palette rows used.
    python3 tools/spikes/soma-combat/aria_oam.py [--weapon N] [--soul N] [--tag T]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
import lab as L  # noqa: E402
from aria_dump import oam_entries  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weapon", type=int)
    ap.add_argument("--soul", type=int)
    ap.add_argument("--tag", default="aria-oam")
    a = ap.parse_args()
    lab = L.Lab(a.tag, None, variant="lab-" + a.tag)
    rom = open(L.C.rom("aria"), "rb").read()
    t, rec, where = lab.t, [], {}
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        lab.equip(a.weapon, a.soul)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(20)
        seq = [("soul", "UP+B", 2), ("soul-rest", None, 70), ("stand-b", "B", 2), ("stand-rest", None, 40),
               ("air", "A", 10), ("air-b", "A+B", 2), ("air-hold", "A", 20), ("air-land", None, 50),
               ("crouch", "DOWN", 24), ("crouch-b", "DOWN+B", 2), ("crouch-hold", "DOWN", 40), ("up", None, 20),
               ("turn", "RIGHT", 6), ("turn-rest", None, 30), ("r-soul", "UP+B", 2), ("r-soul-rest", None, 40),
               ("r-b", "B", 2), ("r-rest", None, 40)]
        for name, k, n in seq:
            t.keys(k)
            for f in range(n):
                t.run(1)
                oam = [e for e in oam_entries(t.mem(0x07000000, 1024)) if e["tile"] >= 0x300 or e["y"] > 40]
                body = [e for e in oam if e["tile"] == 0x390]
                ent = t.mem(L.ENT, 0x84)
                row = {"seq": name, "f": f, "anim": ent[0x6D], "entry": ent[0x6E], "state": ent[0x0A],
                       "ex": int.from_bytes(ent[0x42:0x44], "little", signed=True),
                       "ey": int.from_bytes(ent[0x46:0x48], "little", signed=True),
                       "body": body[:1], "other": [e for e in oam if not 0x390 <= e["tile"] < 0x410],
                       "ents": [(i, int.from_bytes(b[0x42:0x44], "little", signed=True),
                                 int.from_bytes(b[0x46:0x48], "little", signed=True), b[0x6D], b[0x6E])
                                for i in range(1, 17) for b in [t.mem(L.ENT + i * 0x84, 0x84)]
                                if int.from_bytes(b[0:4], "little")]}
                for e in row["other"]:
                    w = (8, 16, 32, 64)[e["size"]] if e["shape"] == 0 else None
                    for tl in range(e["tile"], e["tile"] + 1):
                        if tl not in where:
                            d = t.mem(0x06010000 + tl * 32, 32)
                            p = rom.find(d) if any(d) else -1
                            where[tl] = "0x%08X" % (0x08000000 + p) if p >= 0 else None
                    e["src"] = where[e["tile"]]
                rec.append(row)
                if (name, f) in (("soul-rest", 4), ("soul-rest", 14), ("soul-rest", 40), ("air-hold", 6),
                                 ("crouch-hold", 6), ("stand-rest", 6)):
                    t.shot(os.path.join(lab.out, "oam-%s-%02d.png" % (name, f)))
        rec.append({"pal": t.mem(0x05000200, 0x200).hex()})
    finally:
        lab.close()
    lab.save("oam.json", rec)
    last = None
    for r in rec[:-1]:
        bx, by = (r["body"][0]["x"], r["body"][0]["y"]) if r["body"] else (None, None)
        desc = [(hex(e["tile"]), e["shape"], e["size"], e["hflip"], e["pal"], e["prio"],
                 e["x"] - bx if bx is not None else e["x"], e["y"] - by if by is not None else e["y"], e["src"])
                for e in r["other"]]
        key = (r["seq"][:4], r["anim"], str(desc))
        if key != last:
            print(r["seq"], r["f"], "anim", r["anim"], r["entry"], "st", r["state"], "ent", (r["ex"], r["ey"]),
                  "body", (bx, by, r["body"][0]["hflip"] if r["body"] else None), desc, r["ents"])
            last = key


if __name__ == "__main__":
    main()
