#!/usr/bin/env python3
"""soma-mode spike (research only): the dive kick's landing in Aria, from several heights, and the Giant Bat during its
hard landing (round 6's playtest batch, lane E; the lead, 2026-11-21: "Dive Kick has the slow hard fall on landing for
any dive-kick. Compare to Aria behavior, there should be no hard fall when dive-kicking from low-height, and using
giant bat should instantly cancel any end-lag from a hard fall"; docs/design/m8-soma-engine-r6.md 9).

The soma-combat lab's image: New as Soma, a hand-over to the castle room of ARRIVAL (default 0x8002, 00-00), Malphas
(ability soul 2, the double jump) and Kicker Skeleton (3) owned and on, the Giant Bat (blue soul 2) given and equipped
when BAT=1, MP 400. Each TRIAL is "K" or "K/R@n": back at the same place first; A held JUMP frames (default 4), then
A again on frame DJ (default 12) for DJH frames (default 2: the double jump), DOWN+A on frame DJ + K (the kick); with
"R@n", R pressed on the n-th frame after the landing frame (n may be 0). Per frame his state (+0x0A), animation, flags,
place and vertical speed; for each trial the kick's first frame and height above the floor, its frames, the speed on
the frame before the landing, and the states and animations from the landing.

Writes build/soma-combat/dive-land<TAGX>/land.json (states and places only, no ROM bytes).

    TRIALS="0,6,10,14,18" python3 tools/spikes/soma-mode/dive_land.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

ABIL_INV, ABIL_ON = L.ARIA_PLAYER + 0x136, L.ARIA_PLAYER + 0x13A
A_BLUE, A_BLUE_INV = L.ARIA_PLAYER + 0x0E, L.ARIA_PLAYER + 0xF8
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E          # Aria's camera (px)


def main():
    trials = [s for s in os.environ.get("TRIALS", "0,10").split(",") if s]
    jump, dj, djh = (int(os.environ.get(k, v)) for k, v in (("JUMP", "4"), ("DJ", "12"), ("DJH", "2")))
    frames = int(os.environ.get("FRAMES", "120"))
    d = os.environ.get("DIR", "LEFT")
    o = "RIGHT" if d == "LEFT" else "LEFT"
    lab = L.Lab("dive-land" + os.environ.get("TAGX", ""), None, variant="lab-spear")
    t = lab.t
    res = {"trials": {}}

    def row():
        e = t.mem(L.ENT, 0x84)
        a = int.from_bytes(e[0x68:0x6C], "little")
        return {"state": e[0x0A], "anim": lab.ptrs.index(a) if a in lab.ptrs else None,
                "flags": "%08X" % int.from_bytes(e[0x10:0x14], "little"), "air": bool(e[0x10] & 2),
                "x": round(int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0 + t.read(CAM_X, 16), 3),
                "y": round(int.from_bytes(e[0x44:0x48], "little", signed=True) / 65536.0 + t.read(CAM_Y, 16), 3),
                "vy": round(int.from_bytes(e[0x4C:0x50], "little", signed=True) / 65536.0, 4)}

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
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8002"), 0))
        t.write(ABIL_INV + 1, 8, t.read(ABIL_INV + 1, 8) | 0x11)       # souls 2 and 3 owned (byte 1's two nibbles)
        t.write(ABIL_ON, 8, t.read(ABIL_ON, 8) | 0x0C)
        if os.environ.get("BAT"):
            t.write(A_BLUE_INV + 1, 8, t.read(A_BLUE_INV + 1, 8) | 0x01)   # blue soul 2: byte 1's low nibble
            t.write(A_BLUE, 8, 2)
        t.write(L.A_MP + 4, 16, 400)
        t.write(L.A_MP, 16, 400)
        t.keys(d)
        t.run(int(os.environ.get("WALK", "60")))
        t.keys("none")
        t.run(30)
        x0 = ax()
        floor = row()["y"]
        res.update(x0=x0, floor=floor)
        for tr in trials:
            goto(x0)
            t.write(L.A_MP, 16, 400)
            k, _, rr = tr.partition("/")
            k = int(k)
            r_at = int(rr.split("@")[1]) if rr else None
            rows, land = [], None
            for f in range(frames):
                keys = []
                if f < jump or dj <= f < dj + djh:
                    keys.append("A")
                if f == dj + k:
                    keys = ["DOWN", "A"]
                if land is not None and r_at is not None and f == land + 1 + r_at:
                    keys.append("R")
                ks = "+".join(keys) if keys else "none"
                t.keys(ks)
                t.run(1)
                r = row()
                r.update(f=f, keys=ks)
                rows.append(r)
                if land is None and f > dj + k and not r["air"]:
                    land = f
            t.keys("none")
            t.run(60)
            for _ in range(3):                  # (a bat ends with R again: back on his feet before the next trial)
                if row()["state"] != 8:
                    break
                t.keys("R")
                t.run(2)
                t.keys("none")
                t.run(90)
            kick = next((r["f"] for r in rows if r["state"] == 7), None)
            out = {"kick_from": kick, "land": land, "rows": rows}
            if kick is not None and land is not None:
                out.update(height=round(floor - rows[kick]["y"], 2), kick_frames=land - kick,
                           vy_before=rows[land - 1]["vy"], vy_land=rows[land]["vy"],
                           after=[(r["state"], r["anim"]) for r in rows[land:land + 40]])
            res["trials"][tr] = out
            st4 = sum(1 for r in rows[land:] if r["state"] == 4) if land else None
            print("%-8s kick f%s h=%s frames=%s vy_before=%s -> landing states %s (state-4 frames %s)" % (
                tr, kick, out.get("height"), out.get("kick_frames"), out.get("vy_before"),
                [r["state"] for r in rows[land:land + 8]] if land else None, st4),
                [(r["f"] - land, r["keys"], r["state"], r["anim"]) for r in rows[land:land + 10]] if land and r_at is not None
                else "")
    finally:
        lab.close()
    lab.save("land.json", res)


if __name__ == "__main__":
    main()
