#!/usr/bin/env python3
"""soma-souls spike (research only, lane O2 of round 4): Lubicant and Headhunter in the castle (docs/design/
m8-soma-souls.md 13). The soma-combat lab's image, New as Soma, the soul owned and equipped (a fresh New each), then his
HP (Lubicant) or his souls collected (gEwramData + 0x13264, Headhunter) set to each test value and his ATK, DEF, STR,
CON, INT, LCK (0x020131EE ..) read 30 frames later. Writes build/soma-combat/yellow-scaled/scaled.json.

    python3 tools/spikes/soma-souls/yellow_scaled.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

A_YELLOW, A_YELLOW_INV = L.ARIA_PLAYER + 0x0F, L.ARIA_PLAYER + 0x112
CUR, SOULS = 0x020131EE, 0x02013264


def stats(t):
    m = t.mem(CUR, 12)
    return [int.from_bytes(m[i:i + 2], "little", signed=True) for i in range(0, 12, 2)]


def main():
    lab = L.Lab("yellow-scaled", None, variant="lab-spear")
    t = lab.t
    out = {}
    try:
        for name, soul, field, values in (("none", None, "hp", (320, 160, 1)), ("Lubicant", 12, "hp", (320, 240, 160, 80, 1)),
                                          ("Headhunter", 13, "souls", (0, 15, 16, 48, 511, 512, 600))):
            lab.new_soma()
            t.run(10)
            if soul is not None:
                t.write(A_YELLOW_INV + soul // 2, 8, t.read(A_YELLOW_INV + soul // 2, 8) | (1 << (4 * (soul & 1))))
                t.write(A_YELLOW, 8, soul + 1)
            t.run(30)
            rows = []
            for v in values:
                t.write(L.A_HP if field == "hp" else SOULS, 16, v)
                t.run(30)
                rows.append({field: v, "maxhp": t.read(L.ARIA_PLAYER + 0x22, 16), "souls": t.read(SOULS, 16),
                             "stats": dict(zip(("atk", "def", "str", "con", "int", "lck"), stats(t)))})
            out[name] = rows
            for r in rows:
                print(name, field, r[field], r["stats"])
    finally:
        lab.close()
    lab.save("scaled.json", out)


if __name__ == "__main__":
    main()
