#!/usr/bin/env python3
"""soma-souls spike (research only, lane O2 of round 4): what Iron Golem and Zombie Officer do to a hit on Soma in the
castle (docs/design/m8-soma-souls.md 8). The soma-combat lab's image: New as Soma, the yellow soul owned and equipped
in his player block (a fresh New for each run: m8-soma-souls.md 4's trap), a hand-over to the castle corridor 00-00
(arrival 0x8002, its right door), then a walk RIGHT into the room's zombies, jumping or not, until his HP falls; then
per frame for 90 frames his entity: state +0x0A, flags +0x10, x, y, vx, vy, ay (+0x54), animation, +0x70..+0x7F, HP,
the keys held. Optionally A pressed on chosen frames after the hit (Zombie Officer's recovery). Writes
build/soma-combat/o2-hits-<tag>/hits.json (positions and states only).

    python3 tools/spikes/soma-souls/o2_hits.py TAG [--soul N] [--air] [--press F,F] [--walk 400] [--frames 90]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

A_YELLOW, A_YELLOW_INV = L.ARIA_PLAYER + 0x0F, L.ARIA_PLAYER + 0x112
FLAGS = 0x02013260


def row(lab):
    t = lab.t
    r = lab.aria_row()
    e = bytes.fromhex(r.pop("e"))
    r.pop("ents")
    r["flags"] = "%08X" % int.from_bytes(e[0x10:0x14], "little")
    r["ay"] = int.from_bytes(e[0x54:0x58], "little", signed=True) / 65536.0
    r["ax"] = int.from_bytes(e[0x50:0x54], "little", signed=True) / 65536.0
    r["e70"] = e[0x70:0x80].hex()
    r["yflags"] = "%08X" % t.read(FLAGS, 32)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--soul", type=int, default=-1)
    ap.add_argument("--air", action="store_true")
    ap.add_argument("--jump", type=int, default=-1, help="walk frame to press A at (held 16 frames)")
    ap.add_argument("--press", default="")
    ap.add_argument("--hold", type=int, default=1)
    ap.add_argument("--walk", type=int, default=400)
    ap.add_argument("--frames", type=int, default=90)
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x8002)
    ap.add_argument("--dir", default="RIGHT")
    ap.add_argument("--mp", type=int, default=None, help="his MP set to this after the soul is equipped")
    a = ap.parse_args()
    press = [int(x) for x in a.press.split(",") if x]
    lab = L.Lab("o2-hits-" + a.tag, None, variant="lab-spear")
    t = lab.t
    out = {"soul": a.soul, "air": a.air, "press": press, "before": [], "after": []}
    try:
        lab.new_soma()
        lab.aria_goto(a.arrival)
        if a.soul >= 0:
            s = a.soul
            t.write(A_YELLOW_INV + s // 2, 8, t.read(A_YELLOW_INV + s // 2, 8) | (1 << (4 * (s & 1))))
            t.write(A_YELLOW, 8, s + 1)
        if a.mp is not None:
            t.write(L.A_MP, 16, a.mp)
        t.run(5)
        hp0 = t.read(L.A_HP, 16)
        hit = None
        for f in range(a.walk):
            k = a.dir
            if (a.air and (f % 40) < 16) or (0 <= a.jump <= f < a.jump + 16):
                k = a.dir + "+A"
            t.keys(k)
            t.run(1)
            r = row(lab)
            r.update(f=f, keys=k)
            out["before"].append(r)
            if r["hp"] < hp0:
                hit = f
                break
        out["hit"] = hit
        if hit is None:
            print("no hit in", a.walk, "frames")
        else:
            print("hit at walk frame", hit, "hp", hp0, "->", out["before"][-1]["hp"])
            for f in range(a.frames):
                k = "A" if any(p <= f < p + a.hold for p in press) else "none"
                t.keys(k)
                t.run(1)
                r = row(lab)
                r.update(f=f, keys=k)
                out["after"].append(r)
                if f in (0, 4, 12, 30):
                    t.shot(os.path.join(lab.out, "after-%02d.png" % f))
    finally:
        lab.close()
    lab.save("hits.json", out)
    prev = None
    for r in out["before"][-3:] + [dict(x, after=1) for x in out["after"]]:
        key = (r["state"], r["flags"], r["anim"], r["e70"], round(r["vx"], 3), r["keys"])
        if key != prev or r.get("f", 0) % 10 == 0:
            print({k: r[k] for k in ("f", "state", "flags", "anim", "x", "y", "vx", "vy", "ay", "e70", "hp", "keys")},
                  "after" if r.get("after") else "before")
            prev = key


if __name__ == "__main__":
    main()
