#!/usr/bin/env python3
"""soma-mode spike (research only): UP+B in vanilla Aria with no red soul, and with a red soul he cannot throw (no
MP), for the station (docs/design/m8-soma-mode.md 45; the lead's rule of 2026-11-12, m3-heroes.md decision 14). The
soma-combat lab's image: New as Soma, a hand-over to the castle room of 0x8001, a step LEFT; per case the red soul
byte and MP set, then UP+B (2 frames) standing, in the air (A held 6 frames first) and crouched (DOWN+UP+B is not a
case: DOWN wins); per frame his state byte (+0x0A), animation, MP and new entities. Writes
build/soma-combat/upb/upb.json.

    python3 tools/spikes/soma-mode/upb.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

CASES = [(n, int(r), int(m)) for n, r, m in (c.split(":") for c in os.environ.get("CASES", "none:0:80,skel-nomp:1:0,skel:1:80").split(","))]


def main():
    lab = L.Lab("upb", None, variant="lab-spear")
    t = lab.t
    out = {}
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(40)
        for name, red, mp in CASES:
            for stance, pre in (("stand", []), ("air", [("A", 6)])) + ((("again", [("UP+B", 2), ("none", 23)]),)
                                                                     if name == "skel" else ()):
                t.write(L.A_RED_INV, 8, 1)
                t.write(L.A_RED, 8, red)
                t.write(L.A_MP, 16, mp)
                t.run(3)
                rows = []
                for k, n in pre + [("A+UP+B" if stance == "air" else "UP+B", 2), ("none", 40)]:
                    t.keys(k)
                    for _ in range(n):
                        t.run(1)
                        r = lab.aria_row()
                        rows.append({"k": k, "st": r["state"], "anim": r["anim"], "mp": r["mp"], "y": r["y"],
                                     "ents": [e[1] for e in r["ents"]]})
                t.keys("none")
                t.run(60)
                out["%s-%s" % (name, stance)] = rows
    finally:
        lab.close()
    lab.save("upb.json", out)
    for name, rows in out.items():
        print("==", name)
        last = None
        for i, r in enumerate(rows):
            key = (r["st"], r["anim"], r["mp"], tuple(r["ents"]))
            if key != last:
                print("%3d %-7s st %d anim %s mp %d ents %s" % (i, r["k"], r["st"], r["anim"], r["mp"], r["ents"]))
                last = key


if __name__ == "__main__":
    main()
