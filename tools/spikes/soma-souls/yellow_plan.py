#!/usr/bin/env python3
"""soma-souls spike (research only, lane O2 of round 5): a yellow soul in the castle under a key plan, for the flag souls
(docs/design/m8-soma-souls.md 15; with --blue, a blue soul for 17 on). The soma-combat lab's image: New as Soma, the yellow soul (Aria's index, 0-based)
owned and equipped in his player block, optionally a red soul, HP and MP set, a hand-over to a castle arrival, then the
plan; per frame his state +0x0A, flags +0x10, place, animation, HP, MP, the soul flags word (gEwramData + 0x13260),
the entities in use (slot, update pointer, place relative to him, +0x12). Writes
build/soma-combat/yplan-<tag>/plan.json (positions and figures only, no ROM bytes).

    python3 tools/spikes/soma-souls/yellow_plan.py TAG --soul 6 --hp 100 --plan "RIGHT:320,B:2,none:30"
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

A_YELLOW, A_YELLOW_INV = L.ARIA_PLAYER + 0x0F, L.ARIA_PLAYER + 0x112
FLAGS = 0x02013260
CUR = 0x020131EE                  # currentStats as yellow_scaled.py reads them: ATK, DEF, STR, CON, INT, LCK


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--soul", type=int, default=-1)
    ap.add_argument("--red", type=int, default=None)
    ap.add_argument("--blue", type=int, default=None, help="a blue soul's equipped byte, owned and equipped too")
    ap.add_argument("--hp", type=int, default=None)
    ap.add_argument("--mp", type=int, default=None)
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x8002)
    ap.add_argument("--from", dest="log_from", type=int, default=0)
    ap.add_argument("--shots", default="")
    a = ap.parse_args()
    lab = L.Lab("yplan-" + a.tag, None, variant="lab-spear")
    t = lab.t
    shots = {int(x) for x in a.shots.split(",") if x}
    out = {"soul": a.soul, "plan": a.plan, "rows": []}
    try:
        lab.new_soma()
        lab.aria_goto(a.arrival)
        if a.soul >= 0:
            s = a.soul
            t.write(A_YELLOW_INV + s // 2, 8, t.read(A_YELLOW_INV + s // 2, 8) | (1 << (4 * (s & 1))))
            t.write(A_YELLOW, 8, s + 1)
        if a.red is not None:
            lab.equip(red=a.red)
        if a.blue is not None:
            b = a.blue - 1
            t.write(L.ARIA_PLAYER + 0xF8 + b // 2, 8, t.read(L.ARIA_PLAYER + 0xF8 + b // 2, 8) | (1 << (4 * (b & 1))))
            t.write(L.ARIA_PLAYER + 0x0E, 8, a.blue)
        t.run(5)
        if a.hp is not None:
            t.write(L.A_HP, 16, a.hp)
        if a.mp is not None:
            t.write(L.A_MP, 16, a.mp)
        f = 0
        for step in a.plan.split(","):
            k, n = step.split(":")
            t.keys(k if k != "none" else None)
            for _ in range(int(n)):
                t.run(1)
                if f >= a.log_from:
                    r = lab.aria_row()
                    e = bytes.fromhex(r.pop("e"))
                    r["flags"] = "%08X" % int.from_bytes(e[0x10:0x14], "little")
                    r["yflags"] = "%08X" % t.read(FLAGS, 32)
                    m = t.mem(CUR, 12)
                    r["stats"] = [int.from_bytes(m[i:i + 2], "little", signed=True) for i in range(0, 12, 2)]
                    r["near"] = []
                    for i in range(1, 0x49):
                        b = bytes(t.mem(L.ENT + i * 0x84, 0x48))
                        if not int.from_bytes(b[0:4], "little"):
                            continue
                        x = int.from_bytes(b[0x40:0x44], "little", signed=True) / 65536.0
                        y = int.from_bytes(b[0x44:0x48], "little", signed=True) / 65536.0
                        if abs(x - r["x"]) < 80 and abs(y - r["y"]) < 80:
                            r["near"].append((i, "%08X" % int.from_bytes(b[0:4], "little"), round(x - r["x"], 2),
                                              round(y - r["y"], 2), int.from_bytes(b[0x12:0x14], "little",
                                                                                   signed=True), b[0x0A]))
                    r.pop("ents", None)
                    r.update(f=f, keys=k)
                    out["rows"].append(r)
                if f in shots:
                    t.shot(os.path.join(lab.out, "yplan-%03d.png" % f))
                f += 1
        t.keys("none")
    finally:
        lab.close()
    lab.save("plan.json", out)


if __name__ == "__main__":
    main()
