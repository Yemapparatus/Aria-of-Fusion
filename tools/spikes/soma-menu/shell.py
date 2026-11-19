#!/usr/bin/env python3
"""soma-menu spike (research only): his menu's plumbing on the station (docs/design/m9-soma-menu.md). The playtest
image (soma-fixes-1118's build), New as SOMA, the station, Main Deck room 8: START (his menu: struct Am at
0x03006780), B; SELECT (Fusion's map), B; then RIGHT (he walks). Screenshots under build/soma-menu/shell/.

    python3 tools/spikes/soma-menu/shell.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_walker as SW  # noqa: E402
from emu_checks.soma_quarantine_bay import build_image  # noqa: E402
from emu_checks.soma_fixes_1119b import door_to  # noqa: E402
import sram_trace as T  # noqa: E402

AM = 0x03006780


def am(t):
    b = t.mem(AM, 12)
    return {"want": b[0], "step": b[1], "saved": b[4], "bldy": b[5], "opened": b[6] | b[7] << 8,
            "pause_btn": hex(t.read(0x03001456, 16)), "mode": t.read(0x03000BDE, 16) if False else None}


def main():
    img, _ = build_image("menu-shell", "", {}, "mars")
    out = "build/soma-menu/shell"
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P = []
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(40)
        print("in play", am(t), "x", t.read(SW.F_X, 16))
        t.shot(os.path.join(out, "0-play.png"))
        for name, key, wait in (("start", "START", 50), ("b", "B", 80), ("select", "SELECT", 60), ("b2", "B", 80)):
            t.keys(key)
            t.run(2)
            t.keys("none")
            t.run(wait)
            print(name, am(t))
            t.shot(os.path.join(out, "%s.png" % name))
        x0 = t.read(SW.F_X, 16)
        t.keys("RIGHT")
        t.run(30)
        t.keys("none")
        print("walks", x0, "->", t.read(SW.F_X, 16))
        t.shot(os.path.join(out, "walk.png"))
    finally:
        t.close()


if __name__ == "__main__":
    main()
