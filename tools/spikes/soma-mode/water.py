#!/usr/bin/env python3
"""soma-mode spike (research only): Soma in Aria's water, with no yellow soul, with Undine and with Skula
(docs/design/m8-soma-mode.md 32). The soma-combat lab's image: New as Soma, a hand-over to a castle arrival
(ARRIVAL, default 0x8017, the transition room 00-04's left edge), PRE walks him from there (default "LEFT:150", into
the Underground Reservoir 07-00), YELLOW=0/1/2 equips no yellow soul, Undine (1) or Skula (2) (and gives it), then the
key SCRIPT ("name:KEYS:frames,...", KEYS joined by "+", "none" for none). Per frame: his position and velocity, the
player entity's flags (+0x10), Aria's player flags (0x13260), animation and state. Screenshots every SHOT frames of
PRE. Writes build/soma-combat/<TAG>/water.json.

    YELLOW=2 TAG=water-skula python3 tools/spikes/soma-mode/water.py [SCRIPT]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

A_YELLOW, A_YELLOW_INV = L.ARIA_PLAYER + 0x0F, L.ARIA_PLAYER + 0x112
FLAGS = 0x02013260
DEFAULT = "idle:none:60"


def steps_of(s):
    return [(a, b, int(c)) for a, b, c in (x.split(":") for x in s.split(","))]


def main():
    script = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    arrival = int(os.environ.get("ARRIVAL", "0x8017"), 0)
    pre = os.environ.get("PRE", "LEFT:150")
    yellow = int(os.environ.get("YELLOW", "0"))
    tag = os.environ.get("TAG", "water-%d" % yellow)
    shot_every = int(os.environ.get("SHOT", "30"))
    lab = L.Lab(tag, None, variant="lab-spear")
    t = lab.t
    out = {"track": [], "pre": []}

    kill = [int(k, 16) for k in os.environ.get("KILL", "").split(",") if k]

    def tick():
        """KILL=ptr,...: entities whose update pointer is listed are moved far below the room every frame (the fish
        of 07-04 would hit him and spoil the measurement)."""
        t.run(1)
        for i in range(1, 64):
            a = L.ENT + i * 0x84
            if t.read(a, 32) in kill:
                t.write(a + 0x44, 32, 0x7F000000)

    def row(name, f):
        r = lab.aria_row()
        e = bytes.fromhex(r["e"])
        return {"seq": name, "f": f, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"], "anim": r["anim"],
                "state": r["state"], "b": e[0x0B], "e10": int.from_bytes(e[0x10:0x14], "little"),
                "f13260": t.read(FLAGS, 32), "e54": int.from_bytes(e[0x54:0x58], "little", signed=True),
                "ents": r["ents"], "hp": r["hp"],
                "cam": [t.read(0x0200A098, 32) >> 16,
                                                                 t.read(0x0200A09C, 32) >> 16]}
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        if yellow:
            t.write(A_YELLOW_INV + (yellow >> 1), 8,
                    t.read(A_YELLOW_INV + (yellow >> 1), 8) | (1 << (4 * (yellow & 1))))
            t.write(A_YELLOW, 8, yellow)
        n = 0
        for name, k, cnt in steps_of(pre.replace(":", ":", 1) if ":" in pre and pre.count(":") > 1
                                     else "pre:" + pre):
            t.keys(k)
            for f in range(cnt):
                tick()
                out["pre"].append(row(name, f))
                if n % shot_every == 0:
                    t.shot(os.path.join(lab.out, "pre-%03d.png" % n))
                n += 1
        for name, k, cnt in steps_of(script):
            t.keys(k)
            for f in range(cnt):
                tick()
                out["track"].append(row(name, f))
                if f in (0, cnt // 2, cnt - 1):
                    t.shot(os.path.join(lab.out, "s-%s-%02d.png" % (name, f)))
        out["allents"] = []
        for i in range(1, 120):
            b = t.mem(L.ENT + i * 0x84, 0x48)
            p = int.from_bytes(b[0:4], "little")
            if p:
                out["allents"].append((i, "%08X" % p, int.from_bytes(b[0x42:0x44], "little", signed=True),
                                       int.from_bytes(b[0x46:0x48], "little", signed=True)))
    finally:
        lab.close()
    lab.save("water.json", out)
    for r in out["pre"][::10] + out["track"]:
        print(r["seq"], r["f"], "(%.3f, %.3f) v(%.4f, %.4f) e10 %08x fl %08x an %s st %d/%d e54 %d cam %r" % (
            r["x"], r["y"], r["vx"], r["vy"], r["e10"], r["f13260"], r["anim"], r["state"], r["b"], r["e54"],
            r["cam"]), "hp", r["hp"])
    if os.environ.get("ENTS"):
        for e in out["allents"]:
            print(e)


if __name__ == "__main__":
    main()
