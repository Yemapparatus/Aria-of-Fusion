#!/usr/bin/env python3
"""Lane W, W2: the station's swing per frame (combat.c struct Cmb, weapons.c struct Ws), to set beside aria_swing.py.
    python3 tools/spikes/soma-weapons-swing/station_swing.py ID [ID ...] [--stance ground|crouch|air] [--tag T]"""
import argparse, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "..", "build", "soma-weapons-swing")
ap = argparse.ArgumentParser()
ap.add_argument("ids", type=int, nargs="+")
ap.add_argument("--stance", default="ground")
ap.add_argument("--tag", default="st")
ap.add_argument("--face", default="LEFT")
a = ap.parse_args()
lab = L.Lab("w2-" + a.tag, None, variant="lab-w2")
t = lab.t
res = {}
try:
    lab.new_soma()
    def edit(b):
        b[0x0C] = a.ids[0]
    print(lab.to_station(0x0001, edit))
    t.keys("RIGHT"); t.run(40); t.keys("none"); t.run(30)
    for w in a.ids:
        t.write(L.SOMA_W, 8, w)
        t.keys("RIGHT"); t.run(6); t.keys("none"); t.run(20)
        t.keys(a.face); t.run(3); t.keys("none"); t.run(40)
        if a.stance == "crouch":
            t.keys("DOWN"); t.run(30)
        if a.stance == "air":
            t.keys("A"); t.run(6)
        hold = {"ground": "none", "crouch": "DOWN", "air": "A"}[a.stance]
        rows = []
        for f in range(64):
            k = ("DOWN+B" if a.stance == "crouch" else "A+B" if a.stance == "air" else "B") if f < 2 else hold
            t.keys(k); t.run(1)
            c = t.mem(0x03006200, 8)
            ws = t.mem(0x03006588, 0x14)
            s = t.mem(0x03006000, 0x80)
            xs, ys = struct.unpack_from("<i", s, 4)[0] >> 8, struct.unpack_from("<i", s, 8)[0] >> 8
            act, row, gun, fr = ws[0], ws[1], ws[2], ws[3]
            l, r, tp, b = struct.unpack_from("<hhhh", ws, 4)
            rows.append({"f": f, "kind": c[0], "anim": c[1], "n": c[3], "t": c[4], "body": s[0x70], "entry": s[0x71],
                         "act": act, "row": row, "gun": gun, "frame": fr,
                         "box": [(l - xs) // 4, (r - 3 - xs) // 4, (tp - ys) // 4, (b - 3 - ys) // 4] if act else None})
        res[w] = rows
        t.keys("none"); t.run(60)
finally:
    lab.close()
os.makedirs(os.path.join(OUT, a.tag), exist_ok=True)
json.dump(res, open(os.path.join(OUT, a.tag, "station.json"), "w"))
for w, rows in res.items():
    print("weapon", w)
    last = None
    for r in rows:
        k = (r["kind"], r["anim"], r["body"], str(r["box"]), r["gun"])
        if k != last:
            print("  f%2d kind%d anim%d n%d t%d body%d e%d act%d box %s gun%d" % (r["f"], r["kind"], r["anim"], r["n"], r["t"], r["body"], r["entry"], r["act"], r["box"], r["gun"]))
            last = k
