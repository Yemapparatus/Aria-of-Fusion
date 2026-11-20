#!/usr/bin/env python3
"""soma-menu spike (research only; round 5, the lead's note of 2026-11-20: "We need an on-screen indicator of which
Doppelganger loadout is selected (A or B)"). Where a mark beside Aria's HUD could live in the castle: Aria's OBJ
VRAM has no free tile (m5-samus-castle.md 22.1), so BG0, the HUD's layer, is measured.

The soma-combat lab's image, New as Soma; in each castle arrival of ARRIVALS (a hand-over), and with Aria's map
(UP+SELECT, as m10's Doppelganger leaves it) and its pause menu shown and closed again in the first: the BG control
registers (char base, screen block of each layer), the BG0 map cells that are not empty and the tiles they name,
and which BG tiles of 0x000-0x3FF (VRAM 0x06000000-0x06007FFF) hold any pixel. Writes
build/soma-menu/castle-bg0/result.json and prints a summary per place.

    python3 tools/spikes/soma-menu/castle_bg0.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "soma-menu", "castle-bg0"))
ARRIVALS = [int(a, 0) for a in os.environ.get(
    "ARRIVALS", "0x8001,0x8000,0x8003,0x8005,0x8007,0x801B,0x801D,0x801F,0x8021,0x8009").split(",")]
WATCH_TILES = range(0x1F0, 0x200)


def place(t, name, shot=True):
    io = t.mem(0x04000000, 0x10)
    cnt = [io[8 + 2 * i] | io[9 + 2 * i] << 8 for i in range(4)]
    m0 = (cnt[0] >> 8 & 31) * 0x800 + 0x06000000
    bg0 = t.mem(m0, 0x800)
    cells = {}
    for i in range(1024):
        v = bg0[2 * i] | bg0[2 * i + 1] << 8
        if v & 0x3FF:
            cells[i] = v
    vram = t.mem(0x06000000, 0x8000)
    used = [n for n in range(0x400) if any(vram[n * 32:(n + 1) * 32])]
    r = {"dispcnt": io[0] | io[1] << 8, "bgcnt": ["%04X" % c for c in cnt],
         "char_bases": [c >> 2 & 3 for c in cnt], "screen_blocks": [c >> 8 & 31 for c in cnt],
         "bg0_cells": len(cells), "bg0_tiles": sorted({v & 0x3FF for v in cells.values()}),
         "bg0_cols_rows": sorted({(i % 32, i // 32) for i in cells})[:80],
         "tiles_with_pixels_0_1ff": [n for n in used if n < 0x200],
         "watch_nonzero": [n for n in WATCH_TILES if n in used]}
    if shot:
        t.shot(os.path.join(OUT, name + ".png"))
    return r


def press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def compress(ns):
    out, s = [], None
    for n in ns:
        if s is None:
            s = e = n
        elif n == e + 1:
            e = n
        else:
            out.append("%X-%X" % (s, e) if s != e else "%X" % s)
            s = e = n
    if s is not None:
        out.append("%X-%X" % (s, e) if s != e else "%X" % s)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    lab = L.Lab("castle-bg0", None, variant="lab-spear")
    t, res = lab.t, {}
    try:
        lab.new_soma()
        for k, arr in enumerate(ARRIVALS):
            lab.aria_goto(arr)
            t.run(20)
            res["%04X" % arr] = place(t, "room-%04X" % arr)
            if k == 0:
                press(t, "UP+SELECT", 60)
                res["map"] = place(t, "map")
                press(t, "B", 60)
                press(t, "SELECT", 2)
                t.run(60)
                res["after-map"] = place(t, "after-map")
                press(t, "START", 70)
                res["menu"] = place(t, "menu")
                press(t, "B", 70)
                res["after-menu"] = place(t, "after-menu")
    finally:
        lab.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    for k, r in res.items():
        print(k, "disp %04X" % r["dispcnt"], "bgcnt", r["bgcnt"], "bg0 cells", r["bg0_cells"], "tiles",
              compress(r["bg0_tiles"]), "| pixels 0-1FF:", compress(r["tiles_with_pixels_0_1ff"]),
              "| 1F0-1FF:", r["watch_nonzero"])


if __name__ == "__main__":
    main()
