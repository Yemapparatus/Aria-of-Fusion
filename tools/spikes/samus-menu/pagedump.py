#!/usr/bin/env python3
"""samus-menu spike (research only): the cells and tiles of Aria's status page while Samus plays the castle.

For the pause-menu piece (the lead's second report: no portrait, Soma's stats under her name): the page's BG1 and BG0
maps are dumped by cell, so the portrait's own tiles, the stat rows and the tiles no cell of the page refers to (free
for our own glyphs, since the menu loads its graphics again every time it opens) can be read off. Tile numbers,
register values and cell indices only.

    python3 tools/spikes/samus-menu/pagedump.py [rows]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as S  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-menu")


def main():
    rows = int(sys.argv[1]) if len(sys.argv) > 1 else 11
    os.makedirs(OUT, exist_ok=True)
    s = S.Sess(S.image("mars"), OUT, "P", timeout=58)
    t = s.t
    res = {}
    try:
        S.new_samus_to_castle(s)
        S.goto_room(s, 0, 3, 60, 159)
        t.keys("START")
        t.run(4)
        t.keys("none")
        t.run(50)
        s.shot("page")
        dispcnt = t.read(0x04000000, 16)
        bg0cnt, bg1cnt = t.read(0x04000008, 16), t.read(0x0400000A, 16)
        bg1 = 0x06000000 + ((bg1cnt >> 8) & 0x1F) * 0x800
        bg0 = 0x06000000 + ((bg0cnt >> 8) & 0x1F) * 0x800
        res["regs"] = {"dispcnt": "0x%04X" % dispcnt, "bg0cnt": "0x%04X" % bg0cnt, "bg1cnt": "0x%04X" % bg1cnt,
                       "bg1_map": "0x%08X" % bg1, "bg0_map": "0x%08X" % bg0,
                       "bg1_chr": "0x%08X" % (0x06000000 + ((bg1cnt >> 2) & 3) * 0x4000),
                       "bg0_chr": "0x%08X" % (0x06000000 + ((bg0cnt >> 2) & 3) * 0x4000)}
        m1 = [[t.read(bg1 + (r * 32 + c) * 2, 16) for c in range(32)] for r in range(rows)]
        m0 = [[t.read(bg0 + (r * 32 + c) * 2, 16) for c in range(32)] for r in range(rows)]
        res["bg1"] = ["r%02d " % r + " ".join("%04X" % v for v in m1[r][:24]) for r in range(rows)]
        res["bg0"] = ["r%02d " % r + " ".join("%04X" % v for v in m0[r][:24]) for r in range(rows)]
        # which tiles of each character block the whole page refers to (all 32 rows), and so which are free
        used1, used0 = set(), set()
        for r in range(20):
            for c in range(32):
                used1.add(t.read(bg1 + (r * 32 + c) * 2, 16) & 0x3FF)
                used0.add(t.read(bg0 + (r * 32 + c) * 2, 16) & 0x3FF)
        res["bg1_used"] = sorted(used1)
        res["bg0_used"] = sorted(used0)
        res["bg1_free_runs"] = runs(sorted(set(range(0x200)) - used1))
        res["bg0_free_runs"] = runs(sorted(set(range(0x200)) - used0))
    finally:
        s.close()
    S.dump(os.path.join(OUT, "pagedump.json"), res)
    for k in ("regs",):
        print(k, res[k])
    for line in res["bg1"]:
        print("BG1", line)
    for line in res["bg0"]:
        print("BG0", line)
    print("BG1 free runs", res["bg1_free_runs"][:12])
    print("BG0 free runs", res["bg0_free_runs"][:12])


def runs(xs):
    out = []
    for v in xs:
        if out and out[-1][1] + 1 == v:
            out[-1][1] = v
        else:
            out.append([v, v])
    return ["0x%X-0x%X" % (a, b) for a, b in out if b - a >= 3]


if __name__ == "__main__":
    main()
