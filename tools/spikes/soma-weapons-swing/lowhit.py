#!/usr/bin/env python3
"""Lane W, W2: does Aria's standing slash reach a low enemy? Measured by effect in the castle.

New as Soma, a hand-over to the Castle Corridor 00-00 (arrival 0x8002), a walk right until an enemy of the kind asked
for (its update function) is on screen; then every frame the enemy is pinned on the floor at DIST px in front of him
(its own AI, picture and boxes run; only its place is written), and he swings standing, then crouched, then standing
again with the enemy's hurt box written over (the box table, every frame) to a given height. Reported: the enemy's
whole 0x84-byte entity before and after each swing (the bytes that change on a hit show where its health is), its
boxes, and Soma's weapon box per frame.

    python3 tools/spikes/soma-weapons-swing/lowhit.py [--upd 0887B311] [--dist 20] [--weapon 0] [--box x,y,w,h]
"""
import argparse, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from aria_swing import ents, BOXES  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--upd", default="0887B311")
ap.add_argument("--dist", type=int, default=20)
ap.add_argument("--weapon", type=int, default=0)
ap.add_argument("--walk", type=int, default=900)
ap.add_argument("--box", default=None, help="hurt box written over the enemy's: x,y,w,h")
ap.add_argument("--plan", default="B,DOWN+B,B")
ap.add_argument("--tag", default="lowhit")
a = ap.parse_args()
lab = L.Lab("w2-" + a.tag, None, variant="lab-w1")
t = lab.t
res = {"walk": None, "swings": []}
try:
    lab.new_soma()
    lab.aria_goto(0x8002)
    for _ in range(3):
        lab.equip(a.weapon)
    for f in range(60):         # a warm-up swing right after the arrival (the first B after it is often not taken)
        t.keys("B" if f < 2 else "none")
        t.run(1)
    slot = None
    for f in range(a.walk):
        t.keys("RIGHT")
        t.run(1)
        e0 = t.mem(L.ENT, 0x84)
        px = struct.unpack_from("<h", e0, 0x42)[0]
        for e in ents(t):
            if e["upd"] == a.upd and 0 < e["x"] - px < 120 and not int(e["c70"][4:6], 16) & 2 and e["c70"][0:2] != "00":
                slot = e["slot"]
                break
        if slot:
            res["walk"] = f
            break
    t.keys("none")
    print("found", a.upd, "in slot", slot, "after", res["walk"], "frames")
    t.shot(os.path.join(lab.out, "found.png"))
    for f in range(int(os.environ.get("WATCH", "0"))):
        t.run(1)
        e = {x["slot"]: x for x in ents(t)}.get(slot)
        e0 = t.mem(L.ENT, 0x84)
        if e:
            print(" watch", f, e["upd"], e["x"] - struct.unpack_from("<h", e0, 0x42)[0], e["y"] - struct.unpack_from("<h", e0, 0x46)[0],
                  e["hurt"], e["c70"], t.mem(L.ENT + slot * 0x84, 0x84)[0x20:0x40].hex())
        else:
            print(" watch", f, "gone")
        if f % 20 == 0:
            t.shot(os.path.join(lab.out, "watch-%03d.png" % f))
    if slot is None:
        raise SystemExit(1)
    base = L.ENT + slot * 0x84

    def pin(dist=None):
        e0 = t.mem(L.ENT, 0x84)
        px, py = struct.unpack_from("<hh", e0, 0x42)[0], struct.unpack_from("<h", e0, 0x46)[0]
        t.write(base + 0x42, 16, (px + (a.dist if dist is None else dist)) & 0xFFFF)
        t.write(base + 0x46, 16, py & 0xFFFF)
        if a.box:
            t.write(base + 0x6F, 8, 0)      # its animation's tick held at 0: its frame (and so its own box) stays
            bi = t.mem(base, 0x84)[0x73]
            x, y, w, h = (int(v) for v in a.box.split(","))
            t.write(BOXES + 8 * bi + 4, 32, (x & 0xFF) | (y & 0xFF) << 8 | w << 16 | h << 24)
        return px, py

    # face it and wait, the enemy pinned far away, until its own hurt box is live (the box table's collision byte +0x72
    # bit 1 clear: a rising zombie's is set until it stands); then a warm-up swing (the first B after the arrival is
    # often not taken), still far away
    for f in range(20):
        pin()
        t.keys("none")
        t.run(1)
    print("enemy collision bytes", t.mem(base, 0x84)[0x70:0x74].hex(), "player hp", t.read(L.A_HP, 16))
    shots = 0
    for k in a.plan.split(","):
        before = t.mem(base, 0x84)
        rows = []
        for f in range(50):
            px, py = pin()
            t.keys(k if f < 2 else ("DOWN" if "DOWN" in k else "none"))
            t.run(1)
            es = {e["slot"]: e for e in ents(t)}
            w = es.get(2)
            en = es.get(slot)
            rows.append({"f": f, "px": px, "py": py, "wbox": w and w["hit"], "wact": w and not int(w["c70"][4:6], 16) & 2,
                         "wx": w and w["x"], "wy": w and w["y"], "wflip": w and w["flip"],
                         "ex": en and en["x"], "ey": en and en["y"], "ehurt": en and en["hurt"],
                         "eraw": t.mem(base, 0x84).hex()})
            if f in (6, 10):
                t.shot(os.path.join(lab.out, "%s-%d-%02d.png" % (a.tag, shots, f)))
        after = t.mem(base, 0x84)
        diff = [(hex(i), before[i], after[i]) for i in range(0x84) if before[i] != after[i] and i not in range(0x40, 0x48)]
        print("swing", k, "enemy bytes changed:", diff[:24], "player hp", t.read(L.A_HP, 16), "c70", after[0x70:0x74].hex())
        print("   enemy hurt", rows[8]["ehurt"], "at", rows[8]["ex"] - rows[8]["px"], rows[8]["ey"] - rows[8]["py"],
              "weapon boxes", sorted(set(str((r["wbox"], r["wact"])) for r in rows if r["wbox"])))
        res["swings"].append({"keys": k, "rows": rows, "before": before.hex(), "after": after.hex()})
        shots += 1
        for _ in range(30):
            pin()
            t.keys("none")
            t.run(1)
finally:
    lab.close()
json.dump(res, open(os.path.join(lab.out, a.tag + ".json"), "w"))
