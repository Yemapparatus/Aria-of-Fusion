#!/usr/bin/env python3
"""soma-mode spike (research only): a red soul thrown in mid-air and the landing after it, in Aria (round 6, lane E;
the lead, 2026-11-20: "if a red soul is used in-mid air, the player can cancel the landing lag by backdashing upon
landing. Implement this as in Aria"; docs/design/m8-soma-engine-r6.md 1).

The soma-combat lab's image (hero units, hero-probe): New as Soma, every ability soul given (the back-dash needs Grave
Keeper's), the soul SOUL (Aria's name, as red_soul.py takes it) given and equipped, MP set, a hand-over to the castle
room of ARRIVAL (default 0x8001, 03-23), a walk of WALK frames away from its door. Then each TRIAL in turn, back at the
same place facing DIR first: A held for JUMP frames (a jump), KEY (default UP+B) pressed on frame THROW of the jump (3
frames held), FRAMES frames in all; per frame his state (+0x0A), substate (+0x0B), counter (+0x0D), flags (+0x10),
animation, place and speed, MP. A trial "none" (no other key) runs first and gives the landing frame (the first frame
after which he is not in the air); then each of TRIALS: "L@k" (L pressed on the frame k frames after that landing frame;
k may be negative), "B@k", "A@k", "DIR@k" (the other direction held for 8 frames from frame k), "THROW@n" (the
throw on jump frame n instead of THROW), "DJ@n" (A again on jump frame n, 12 frames: the double jump), "noup" (A
alone: no throw); parts joined by "/" (e.g. "THROW@36/L@0"). The "@k" of L, B, A and DIR count from the first
trial's landing. 03-23's ceiling stops a full jump (A held 30) at 38.5 px: JUMP=6 THROW=10 lands on frame 30 clear of it.

Writes build/soma-combat/air-throw-land<TAGX>/land.json (states, counts and places only, no ROM bytes).

    SOUL="Winged Skeleton" WALK=80 JUMP=6 THROW=10 TRIALS="L@0,L@-1,B@0,noup" python3 tools/spikes/soma-mode/air_throw_land.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-souls"))
import lab as L  # noqa: E402
from red_soul import string  # noqa: E402

CAM_X = 0x0200A09A


def main():
    soul = os.environ.get("SOUL", "Winged Skeleton")
    trials = [s for s in os.environ.get("TRIALS", "none").split(",") if s]
    frames = int(os.environ.get("FRAMES", "90"))
    jump = int(os.environ.get("JUMP", "30"))
    throw0 = int(os.environ.get("THROW", "20"))
    key = os.environ.get("KEY", "UP+B")
    d = os.environ.get("DIR", "LEFT")
    o = "RIGHT" if d == "LEFT" else "LEFT"
    tag = "air-throw-land" + os.environ.get("TAGX", "")
    lab = L.Lab(tag, None, variant="lab-spear")
    img = open(lab.img, "rb").read()
    names = [string(img, lab.delta, 0xE3 + i) for i in range(55)]
    idx = names.index(soul)
    t = lab.t
    res = {"soul": soul, "index": idx, "jump": jump, "throw": throw0, "key": key, "dir": d, "trials": {}}

    def row():
        e = t.mem(L.ENT, 0x84)
        a = int.from_bytes(e[0x68:0x6C], "little")
        return {"state": e[0x0A], "sub": e[0x0B], "cnt": e[0x0D], "flags": "%08X" % int.from_bytes(e[0x10:0x14], "little"),
                "air": bool(e[0x10] & 2), "anim": lab.ptrs.index(a) if a in lab.ptrs else None,
                "x": round(int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0 + t.read(CAM_X, 16), 4),
                "y": round(int.from_bytes(e[0x44:0x48], "little", signed=True) / 65536.0, 4),
                "vx": round(int.from_bytes(e[0x48:0x4C], "little", signed=True) / 65536.0, 5),
                "mp": t.read(L.A_MP, 16), "red": t.read(0x02000000 + 0x131BE, 8)}

    def ax():
        return int.from_bytes(t.mem(L.ENT + 0x40, 4), "little", signed=True) / 65536.0 + t.read(CAM_X, 16)

    def goto(xt):
        t.keys(d)
        for _ in range(300):
            if (ax() <= xt) if d == "LEFT" else (ax() >= xt):
                break
            t.run(1)
        t.keys(o)
        for _ in range(300):
            if (ax() >= xt - 2) if d == "LEFT" else (ax() <= xt + 2):
                break
            t.run(1)
        t.keys("none")
        t.run(20)
        t.keys(d)
        t.run(3)
        t.keys("none")
        t.run(60)

    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 0))
        for a_, v in ((0x02013392, 0x11), (0x02013393, 0x11), (0x02013394, 0x11), (0x02013396, 0x3F)):
            t.write(a_, 8, v)
        t.write(L.ARIA_PLAYER + 0xC0 + idx, 8, 1)
        t.write(L.ARIA_PLAYER + 0x0D, 8, idx + 1)
        t.write(L.A_MP + 4, 16, 400)
        t.keys(d)
        t.run(int(os.environ.get("WALK", "40")))
        t.keys("none")
        t.run(20)
        x0 = ax()
        res["x0"] = x0
        ref = None                       # the landing frame of the first trial (a jump is the same every time)
        for tr in ["none"] + trials:
            goto(x0)
            t.write(L.A_MP, 16, int(os.environ.get("MP", "300")))
            t.run(80)                    # the last soul gone
            parts = dict((p_.partition("@")[0], int(p_.partition("@")[2] or 0)) for p_ in tr.split("/"))
            thr = parts.get("THROW", throw0)
            dj = parts.get("DJ")
            rows = []
            for f in range(frames):
                k = []
                if f < jump or (dj is not None and dj <= f < dj + 12):
                    k.append("A")
                if "noup" not in parts and thr <= f < thr + 3:
                    k.append(key)
                if ref is not None:
                    for kind in ("L", "B", "A"):
                        if kind in parts and f == ref + parts[kind]:
                            k.append(kind)
                    if "DIR" in parts and ref + parts["DIR"] <= f < ref + parts["DIR"] + 8:   # (8 frames: 03-23's
                        k.append(o)                                                         # right door crosses)
                ks = "+".join(k) if k else "none"
                t.keys(ks)
                t.run(1)
                r = row()
                r.update(f=f, keys=ks)
                rows.append(r)
            t.keys("none")
            t.run(10)
            landed = next((r["f"] for r in rows if r["f"] > 2 and not r["air"]), None)
            if ref is None:
                ref = landed
                res["landing_frame"] = ref
            res["trials"][tr] = {"landed_on": landed, "rows": rows}
            bd = next((r["f"] for r in rows if r["anim"] == 21), None)
            print("%-8s landed %s  back-dash anim from %s" % (tr, landed, bd))
            print("   ", [(r["f"], r["keys"], r["state"], r["sub"], r["cnt"], r["anim"], int(r["air"]), r["flags"])
                          for r in rows if landed is not None and landed - 3 <= r["f"] <= landed + int(os.environ.get("SHOW", "40"))])
    finally:
        lab.close()
    lab.save("land.json", res)


if __name__ == "__main__":
    main()
