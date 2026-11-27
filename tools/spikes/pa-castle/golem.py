"""Spike (lane PA, batch 14; m15-playtest-castle.md 13): a frozen enemy's box as her platform (the lead, 2026-11-26:
"I froze a Wooden Golem and it had a clipdata that was way too tall").

The MARS demo image (slib), New as SAMUS, her kit (her beams with the Ice Beam); Aria's room request into ROOM at X
(default 03-09, Wooden Golem, enemy 0x22; IDS the enemy ids to look at), RIGHT, then B four times. For each target
entity: its position, both boxes of its hitbox entry (+0 its attack box, +4 the box the player's attack reaches,
cvaos 0x03001A58 + 8 * ent[0x73]), whether it is frozen, and the unit's frozen boxes in her standable list
(samus.c PLATS from FROZEN_FIRST, FROZEN_BOXES of them) and a screenshot.

    ROOM=3-9 X=40 IDS=0x22 python3 tools/spikes/pa-castle/golem.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as L  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
HB = 0x03001A58
PLATS, PLATS_N, F_FIRST, F_N = 0x0203F640, 0x0203F660, 0x0203DC9C, 0x0203DC9D


def s8(v):
    return v - 256 if v & 0x80 else v


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    sec, rm = (int(v) for v in os.environ.get("ROOM", "3-9").split("-"))
    x, y = int(os.environ.get("X", "40")), int(os.environ.get("Y", "120"))
    ids = {int(v, 0) for v in os.environ.get("IDS", "0x22").split(",")}
    tag = os.environ.get("TAG", "%d-%d" % (sec, rm))
    s = L.Sess(L.image("mars"), os.path.join(ROOT, "build", "pa-castle", "golem-" + tag), "g", timeout=90)
    t, p = s.t, s.p
    res = {}
    try:
        L.new_samus_to_castle(s)
        L.kit(t)
        L.goto_room(s, sec, rm, x, y)
        p.run(40)
        p.keys(os.environ.get("FACE", "RIGHT"))
        p.run(3)
        if os.environ.get("WATCHBOX"):           # the golem's hitbox index and boxes over its animation, no shot
            seen = {}
            for k in range(int(os.environ["WATCHBOX"])):
                p.keys("RIGHT" if k % 60 < 20 else "none")
                p.run(1)
                for e in range(0x1B, 0x49):
                    a = P0 + e * SLOT
                    if t.read(a, 32) and t.read(a + 0x36, 8) in ids and s16(t.read(a + 0x34, 16)) > 0:
                        i = t.read(a + 0x73, 8)
                        if i not in seen:
                            h = HB + 8 * i
                            seen[i] = [[s8(t.read(h + o, 8)), s8(t.read(h + o + 1, 8)), t.read(h + o + 2, 8),
                                        t.read(h + o + 3, 8)] for o in (0, 4)]
            res["indices"] = {hex(k): v for k, v in seen.items()}
        for _ in range(int(os.environ.get("SHOTS", "4"))):
            p.keys("B")
            p.run(2)
            p.keys("none")
            p.run(14)
        p.run(10)
        if os.environ.get("WALK"):               # then walk into it: her room x, y every 5 frames
            res["walk"] = []
            for k in range(int(os.environ["WALK"])):
                p.keys(os.environ.get("FACE", "RIGHT"))
                p.run(1)
                if k % 5 == 0:
                    res["walk"].append([(t.read(L.SD + 0x16, 16) >> 2) - 64, t.read(L.SD + 0x18, 16) >> 2,
                                        t.read(L.SD + 1, 8)])
            p.keys("none")
        cam = (t.read(0x0200A09A, 16), t.read(0x0200A09E, 16))
        rec = bytes(t.mem(0x0203D300, 40 * 6))
        frozen = {rec[i * 6 + 4] for i in range(40) if rec[i * 6 + 5]}
        res["targets"] = []
        for e in range(0x1B, 0xD0):
            a = P0 + e * SLOT
            if not t.read(a, 32) or t.read(a + 0x36, 8) not in ids:
                continue
            ex, ey = s16(t.read(a + 0x42, 16)) + cam[0], s16(t.read(a + 0x46, 16)) + cam[1]
            h = HB + 8 * t.read(a + 0x73, 8)
            boxes = [[s8(t.read(h + o, 8)), s8(t.read(h + o + 1, 8)), t.read(h + o + 2, 8), t.read(h + o + 3, 8)]
                     for o in (0, 4)]
            res["targets"].append({"slot": e, "id": hex(t.read(a + 0x36, 8)), "hp": s16(t.read(a + 0x34, 16)),
                                   "pos": [ex, ey], "attack_box": boxes[0], "hurt_box": boxes[1],
                                   "flip": t.read(a + 0x58, 8) >> 6, "frozen": e in frozen})
        f0, fn = t.read(F_FIRST, 8), t.read(F_N, 8)
        res["frozen_boxes"] = [[s16(t.read(PLATS + 8 * i + 2 * k, 16)) for k in range(4)] for i in range(f0, f0 + fn)]
        res["her"] = [(t.read(L.SD + 0x16, 16) >> 2) - 64, t.read(L.SD + 0x18, 16) >> 2]
        s.shot("frozen")
    finally:
        s.close()
    print(json.dumps(res))


if __name__ == "__main__":
    main()
