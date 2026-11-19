#!/usr/bin/env python3
"""soma-menu spike (research only): three small measurements of Aria's pause menu for the survey
(build/soma-menu/aria-menu-survey.md): the six derived stats the pages print (gEwramData+0x131EE, read on the main
page), the hand cursor's sprite x over 64 frames (its wobble), and whether the main cursor is back on SOULSET when the
menu is opened again after closing it on another row. The soma-combat lab's image as aria_menu_probe.py.

    python3 tools/spikes/soma-menu/aria_menu_extra.py

Prints its findings; writes nothing but the tracer's scratch files under build/. One session, under a minute.
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
import aria_menu_probe as M  # noqa: E402


def main():
    lab = L.Lab("aria-menu-extra", None, variant="lab-spear")
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        M.setup(t)
        t.run(20)
        t.keys("START")
        t.run(2)
        t.keys("none")
        t.run(40)
        stats = struct.unpack("<6h", t.mem(0x020131EE, 12))
        print("derived stats at 0x020131EE (6 s16):", stats)
        xs = []
        for _ in range(64):
            t.run(1)
            a0, a1 = struct.unpack("<HH", t.mem(0x07000000, 4))
            x = a1 & 511
            xs.append(x - 512 if x >= 256 else x)
        print("hand OBJ 0 x over 64 frames:", xs)
        for k in ("DOWN", "DOWN"):
            t.keys(k)
            t.run(2)
            t.keys("none")
            t.run(8)
        print("main cursor before closing:", t.read(0x02025553, 8))
        t.keys("B")
        t.run(2)
        t.keys("none")
        t.run(40)
        print("state after closing (0x02000064):", t.read(0x02000064, 8))
        t.keys("START")
        t.run(2)
        t.keys("none")
        t.run(40)
        print("main cursor after opening again:", t.read(0x02025553, 8), "state", t.read(0x02000065, 8))
    finally:
        lab.close()


if __name__ == "__main__":
    main()
