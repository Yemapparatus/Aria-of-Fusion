#!/usr/bin/env python3
"""soma-souls spike (research only): what a stat yellow soul does to Soma's numbers in the castle (vanilla Aria on the
soma-combat lab's image; docs/design/m8-soma-souls.md 4). New as Soma, a hand-over to a castle room, then for each
soul: owned and equipped in his player block (+0x112 nibble, +0x0F byte; Aria's own frame makes the soul's entity
when it is missing, sub_08031F3C), and his current ATK, DEF and STR, CON, INT, LCK (gEwramData + 0x131EE .. 0x131F8,
cvaos ewram.h) read 1, 30 and 90 frames later. A fresh New for each soul: the entity, once made, stays whatever the
byte says next (only Aria's menu deletes it, sub_08031FC4 / sub_080321C4), and a hand-over restores Aria's player
block from the kernel's copy, which undoes the poke (measured: the equipped byte is 0 after it).
Writes build/soma-combat/yellow-stats/stats.json.

    SOULS="21,25" python3 tools/spikes/soma-souls/yellow_stats.py [ARRIVAL]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

A_YELLOW, A_YELLOW_INV = L.ARIA_PLAYER + 0x0F, L.ARIA_PLAYER + 0x112
CUR = 0x020131EE        # currentATK, currentDEF, currentStats[4]


def stats(t):
    m = t.mem(CUR, 12)
    v = [int.from_bytes(m[i:i + 2], "little", signed=True) for i in range(0, 12, 2)]
    return dict(zip(("atk", "def", "str", "con", "int", "lck"), v))


def main():
    arrival = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x8001
    souls = [int(s) for s in os.environ.get("SOULS", "21,24,25,28,29,34").split(",")]
    lab = L.Lab("yellow-stats", None, variant="lab-spear")
    t = lab.t
    out = {"arrival": arrival, "runs": []}
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        out["none"] = stats(t)
        for s in souls:
            lab.new_soma()
            t.run(30)
            row0 = stats(t)
            t.write(A_YELLOW_INV + s // 2, 8, t.read(A_YELLOW_INV + s // 2, 8) | (1 << (4 * (s & 1))))
            t.write(A_YELLOW, 8, s + 1)
            row = {"soul": s, "before": row0, "at": []}
            for n in (1, 29, 60):
                t.run(n)
                row["at"].append(stats(t))
            out["runs"].append(row)
            d = {k: row["at"][2][k] - row0[k] for k in row0}
            print(s, "before", row0, "after 90", row["at"][2], "delta", {k: v for k, v in d.items() if v})
    finally:
        lab.close()
    print("none", out["none"])
    lab.save("stats.json", out)


if __name__ == "__main__":
    main()
