"""Spike (lane PA, batch 14; m15-playtest-castle.md 11): Samus on the Floating Garden's diagonal stairs to the Golem's
block in 05-13 (the lead, 2026-11-26: "Samus got stuck on the stairs in the Garden room containing a Golem").

The MARS demo image (slib), New as SAMUS (the ride and the crossing), her kit; Aria's room request into 05-13, then
her feet put at room (PX, PY) (her gSamusData x and y, X_OFF 64) for 20 frames; then KEYS held for FRAMES frames
(default RIGHT, 200). Her room x, y every 10 frames, the frames her x did not change while a direction was held, and
her pose at the end. HERO=soma does the same walk with Soma (his slot 0's position), for the yardstick.

    PX=250 PY=463 python3 tools/spikes/pa-castle/stairs.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as L  # noqa: E402


def main():
    hero = os.environ.get("HERO", "samus")
    px, py = int(os.environ.get("PX", "250")), int(os.environ.get("PY", "463"))
    s = L.Sess(L.image("mars"), os.path.join(ROOT, "build", "pa-castle", "stairs-" + hero + os.environ.get("TAG", "")), "s", timeout=90)
    t, p = s.t, s.p
    res = {"hero": hero, "trail": []}
    try:
        if hero == "samus":
            L.new_samus_to_castle(s)
            L.kit(t)
        else:
            L.new_soma(s)
            p.run(120)
            t.write(0x02013396, 8, 0)
        cy, cx = max(0, py - 100), max(0, px - 120)
        L.aria_room_request(t, 5, 13, px - cx, py - cy)
        t.write(0x020003FC, 32, cx | (cy << 16))
        p.run(30)
        L.wait_castle_control(s) if hero == "samus" else p.run(60)
        p.run(30)
        if hero == "samus":
            for _ in range(20):
                t.write(L.SD + 0x16, 16, (px + 64) * 4)
                t.write(L.SD + 0x18, 16, py * 4)
                p.run(1)
        p.run(20)

        def where():
            if hero == "samus":
                return [(t.read(L.SD + 0x16, 16) >> 2) - 64, t.read(L.SD + 0x18, 16) >> 2]
            return [L.W.a_x(t), (t.read(0x020004E4 + 0x46, 16) + t.read(0x0200A09E, 16)) & 0xFFFF]
        stuck, last = 0, where()
        plan = []
        for part in os.environ.get("KEYS", "RIGHT").split(","):
            k_, _, n_ = part.partition(":")
            plan += [k_] * int(n_ or os.environ.get("FRAMES", "200"))
        for k, key in enumerate(plan):
            p.keys(key)
            p.run(1)
            w = where()
            stuck += w[0] == last[0]
            last = w
            if k % int(os.environ.get("EVERY", "10")) == 0:
                res["trail"].append(w + ([t.read(L.SD + 1, 8)] if hero == "samus" else []))
        p.keys("none")
        res["end"] = last
        res["stuck_frames"] = stuck
        res["pose"] = t.read(L.SD + 1, 8) if hero == "samus" else None
        res["room"] = list(L.W.a_room(t))
        s.shot("end")
    finally:
        s.close()
    print(json.dumps(res))


if __name__ == "__main__":
    main()
