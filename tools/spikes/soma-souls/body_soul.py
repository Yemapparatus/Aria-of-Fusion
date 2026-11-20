#!/usr/bin/env python3
"""soma-souls spike (research only, round 5 lane O5): a red soul that moves HIM (Werejaguar, Weretiger, Balore: Aria's
UseSoul sub_08019478 by the record's use type +4) as Aria runs it, for its port to the station
(docs/design/m8-soma-souls.md 40.29 on). The soma-combat lab's image: New as Soma, the soul given and equipped, a
castle room, a step away from the arrival's door, then optionally a jump (A) first, then UP+B with keys held after it;
per frame his entity (place and speeds 16.16, flags +0x10, state +0x0A, +0x0B, animation, entry and tick, the
no-damage count of the entity gEwramData+0x13110 points to at +0x1E and its +0x34, his body's OAM entries (tiles
0x380 on) and the OAM entries of the soul (the entities not there before). Writes
build/soma-combat/body-<name><tag>/body.json (positions and counts only, no ROM bytes).

    python3 tools/spikes/soma-souls/body_soul.py NAME [--frames 70] [--dir LEFT] [--hold ""] [--jump 0] [--mp 200]
                                                      [--tag ""]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from aria_dump import oam_entries  # noqa: E402

STRINGS = 0x08506B38
EW_PLAYER_PTR = 0x02013110          # gEwramData (0x02000000) + 0x13110: the player entity's pointer


def string(img, delta, sid):
    q = int.from_bytes(img[STRINGS + delta - 0x08000000 + 4 * sid:][:4], "little") - 0x08000000
    q += 2 if img[q] == 1 else 0
    out = ""
    while 0x20 <= img[q] < 0x7F and len(out) < 40:
        out += chr(img[q])
        q += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--frames", type=int, default=70)
    ap.add_argument("--dir", default="LEFT", help="the walk away from the door, and so his facing")
    ap.add_argument("--hold", default="", help="keys held from the frame after the press (e.g. A, RIGHT)")
    ap.add_argument("--jump", type=int, default=0, help="press A this many frames before UP+B (0: on the ground)")
    ap.add_argument("--mp", type=int, default=200)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    tag = "body-" + a.name.lower().replace(" ", "-") + a.tag
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    idx = names.index(a.name)
    out = {"name": a.name, "byte": idx + 1, "hold": a.hold, "jump": a.jump, "track": []}
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        lab.equip(red=idx + 1)
        if a.mp > t.read(L.ARIA_PLAYER + 0x24, 16):
            t.write(L.ARIA_PLAYER + 0x24, 16, a.mp)
        t.write(L.A_MP, 16, a.mp)
        t.keys(a.dir)
        t.run(40)
        t.keys("none")
        t.run(30)
        r0 = lab.aria_row()
        before = {e[0] for e in r0["ents"]}
        pe = t.read(EW_PLAYER_PTR, 32)
        out["player_ptr"] = "0x%08X" % pe
        if a.jump:
            t.keys("A")
            t.run(a.jump)
        t.keys("UP+B" + ("+A" if a.jump else ""))
        for f in range(a.frames):
            if f == 3:
                t.keys(a.hold or "none")
            t.run(1)
            r = lab.aria_row()
            e = bytes.fromhex(r["e"])
            s32 = lambda o: int.from_bytes(e[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
            p = t.mem(pe, 0x40)
            oam = oam_entries(t.mem(0x07000000, 1024))
            row = {"f": f, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"], "ax": s32(0x50), "ay": s32(0x54),
                   "flags": "0x%08X" % int.from_bytes(e[0x10:0x14], "little"), "state": r["state"], "b": e[0x0B],
                   "anim": r["anim"], "entry": r["entry"], "tick": r["tick"], "mp": r["mp"], "hp": r["hp"],
                   "nodmg": p[0x1E], "p34": p[0x34] | p[0x35] << 8, "f58": e[0x58],
                   "body": [(o["tile"], o["pal"], o["x"], o["y"]) for o in oam if o["tile"] >= 0x380],
                   "soul": []}
            for en in r["ents"]:
                if en[0] in before:
                    continue
                b = t.mem(L.ENT + en[0] * 0x84, 0x84)
                rd = lambda o: int.from_bytes(b[o:o + 4], "little", signed=True) / 65536.0  # noqa: E731
                hb = t.mem(0x03001A58 + 8 * b[0x73], 8) if b[0x73] != 0xFF else b""
                row["soul"].append({"slot": en[0], "upd": en[1], "dx": round(rd(0x40) - r["x"], 3),
                                    "dy": round(rd(0x44) - r["y"], 3), "st": b[0x0A], "fr65": b[0x65],
                                    "f72": b[0x72],
                                    "box": [int.from_bytes(hb[i:i + 1], "little", signed=(i < 2)) for i in range(4)]
                                    if hb else None})
            out["track"].append(row)
    finally:
        lab.close()
    lab.save("body.json", out)
    for r in out["track"]:
        print(r["f"], "(%.3f, %.3f) v(%.3f, %.3f) a(%.4f, %.4f) fl %s st %d b %d an %s/%d/%d nd %d p34 %d body %d mp %d"
              % (r["x"], r["y"], r["vx"], r["vy"], r["ax"], r["ay"], r["flags"], r["state"], r["b"], r["anim"],
                 r["entry"], r["tick"], r["nodmg"], r["p34"], len(r["body"]), r["mp"]),
              [(s["fr65"], s["box"], s["f72"]) for s in r["soul"]])


if __name__ == "__main__":
    main()
