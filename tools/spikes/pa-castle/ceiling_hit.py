"""Spike (lane PA, batch 14; m15-playtest-castle.md 10): jumps into a room's ceiling spikes, Soma against Samus.

The MARS demo image (slib); HERO=soma or samus (New, and for her the ride and the crossing); Aria's room request into
ROOM at X, Y (default 06-21 at 90, 150); then A held 20 frames and let go 20, for FRAMES frames (default 400), drifting
by DRIFT (none, LEFT or RIGHT). Printed: Soma's HP or her energy before and after, the unit's ceiling-spike frames
(0x0203DC2C) and spike hits (0x0203F628), and her head's y against the spike row.

    HERO=samus python3 tools/spikes/pa-castle/ceiling_hit.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as L  # noqa: E402

A_HP = 0x0201327A   # Aria's player HP word (heroes_play A_HP_WORD)


def main():
    hero = os.environ.get("HERO", "soma")
    sec, rm = (int(v) for v in os.environ.get("ROOM", "6-21").split("-"))
    x, y = int(os.environ.get("X", "90")), int(os.environ.get("Y", "150"))
    s = L.Sess(L.image(os.environ.get("KIND", "mars")), os.path.join(ROOT, "build", "pa-castle", "ceil-" + hero), "c",
               timeout=90)
    t, p = s.t, s.p
    res = {"hero": hero}
    try:
        if hero == "samus":
            L.new_samus_to_castle(s)
            L.kit(t)
            if not os.environ.get("KEEP"):
                t.write(L.EQ + 0x0C, 8, (t.read(L.EQ + 0x0C, 8) & ~0x0C) | (0x01 if os.environ.get("HIJUMP") else 0))
            else:
                t.write(L.EQ + 0x0C, 8, (t.read(L.EQ + 0x0C, 8) | 0x04) & ~(0 if os.environ.get("SCREW") else 0x08))
        else:
            L.new_soma(s)
            p.run(120)
            if not os.environ.get("KEEP"):
                t.write(0x02013396, 8, 0)                           # his ability souls off (no double jump)
        res["arrived"] = L.goto_room(s, sec, rm, x, y, hero == "samus")
        p.run(60)
        if os.environ.get("POKE") and hero == "samus":     # her feet put at room (PX, PY) and left to settle
            px, py = (int(v) for v in os.environ["POKE"].split(","))
            for _ in range(20):
                t.write(L.SD + 0x16, 16, (px + 64) * 4)
                t.write(L.SD + 0x18, 16, py * 4)
                p.run(1)
            p.run(20)
            res["placed"] = [(t.read(L.SD + 0x16, 16) >> 2) - 64, t.read(L.SD + 0x18, 16) >> 2]
        hp0 = t.read(L.EQ, 16) if hero == "samus" else t.read(A_HP, 16)
        c0, h0 = t.read(0x0203DC2C, 16), t.read(0x0203F628, 32)
        tops = []
        drift = os.environ.get("DRIFT", "")
        for k in range(int(os.environ.get("FRAMES", "400"))):
            per = int(os.environ.get("PER", "40"))
            keys = ("A" if k % per < per // 2 else "") + ("+" + drift if drift and k % per < per // 2 else drift if drift else "")
            p.keys(keys.strip("+") or "none")
            p.run(1)
            if hero == "samus":
                top = (L.ST if False else 0)  # noqa: F841
                hy = ((t.read(L.SD + 0x18, 16) + (t.read(L.SD + 0x26, 16) - 0x10000 if t.read(L.SD + 0x26, 16) & 0x8000
                                                    else t.read(L.SD + 0x26, 16))) >> 2)
                tops.append(hy)
        p.keys("none")
        res["hp"] = [hp0, t.read(L.EQ, 16) if hero == "samus" else t.read(A_HP, 16)]
        res["ceiling_frames"] = t.read(0x0203DC2C, 16) - c0
        res["spike_hits"] = t.read(0x0203F628, 32) - h0
        res["head_min_y"] = min(tops) if tops else None
        res["at_64"] = sum(1 for h in tops if h <= 64)
        res["room"] = list(L.W.a_room(t))
        s.shot("end")
    finally:
        s.close()
    print(json.dumps(res))


if __name__ == "__main__":
    main()
