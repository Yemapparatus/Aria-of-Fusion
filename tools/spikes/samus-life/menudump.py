#!/usr/bin/env python3
"""Scratch: Aria's pause screen (START) with Samus as the hero: display registers, the visible OAM entries and the BG
map cells of the top-left corner (the portrait and the name), for docs/design/m4-samus-life.md. Tile indices and
register values only."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks.samus_in_aria import _image, choose, unit_symbol, wait_her  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    C.set_out(os.path.join(ROOT, "build", "samus-life", "work"))
    img, info = _image(None, "samus-life-probe")
    upd = unit_symbol(info, "samus", "sm_update")
    hero = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    t = T.Tracer(img, os.path.join(ROOT, "build", "samus-life", "menudump-tmp"))
    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        choose(t, hero)
        if hero == 0:
            wait_her(t, upd)
        else:
            t.run(200)
        t.run(60)
        t.press("START", 4, 60)
        print("state", t.read(0x02000064, 8), t.read(0x02000065, 8), t.read(0x02000066, 8))
        print("DISPCNT %04X" % t.read(0x04000000, 16), "BGCNT", ["%04X" % t.read(0x04000008 + 2 * i, 16) for i in range(4)])
        oam = t.mem(0x07000000, 0x400)
        for i in range(128):
            a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
            if (a0 & 0x300) != 0x200 and not (a0 == 0 and a1 == 0x1E0):
                print("  oam %3d %04X %04X %04X  x %d y %d tile %d pal %d" % (i, a0, a1, a2, a1 & 0x1FF, a0 & 0xFF,
                                                                           a2 & 0x3FF, a2 >> 12))
        for bg in range(4):
            cnt = t.read(0x04000008 + 2 * bg, 16)
            sb = (cnt >> 8) & 0x1F
            m = t.mem(0x06000000 + sb * 0x800, 0x800)
            print("BG%d screen block %d char block %d prio %d" % (bg, sb, (cnt >> 2) & 3, cnt & 3))
            for row in range(0, 20):
                cells = struct.unpack_from("<30H", m, row * 64)
                print("   r%02d " % row + " ".join("%04X" % c if c else "...." for c in cells[:30]))
    finally:
        t.close()


if __name__ == "__main__":
    main()
