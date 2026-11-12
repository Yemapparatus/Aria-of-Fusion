#!/usr/bin/env python3
"""Scratch: her graphics pointers and lengths (Fusion's gSamusGraphicsInfo in her buffer) and how many bytes of her
tile window differ from their source, during her death in the castle. Prints counts only (no ROM bytes)."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks.samus_in_aria import EQ, _image, choose, unit_symbol, wait_her  # noqa: E402
import sram_trace as T  # noqa: E402

PARTS = ((0x04, 0x08, 0), (0x0C, 0x10, 32), (0x14, 0x18, 20), (0x1C, 0x20, 52), (0x30, 0x34, 64), (0x38, 0x3C, 96))


def main():
    C.set_out(os.path.join(ROOT, "build", "samus-life", "work"))
    img, info = _image(None, "samus-life-probe")
    upd = unit_symbol(info, "samus", "sm_update")
    t = T.Tracer(img, os.path.join(ROOT, "build", "samus-life", "gfxdump-tmp"))
    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        choose(t, 0)
        wait_her(t, upd)
        t.run(60)
        t.write(EQ, 16, 0)
        for f in (1, 2, 20, 40, 140, 160):
            t.run(f - (t.frame() if False else 0) if False else 1)
            while t.read(0x0203F602, 16) < f:
                t.run(1)
            g = t.mem(0x02035800 + 0x129C, 0x40)
            print("dying frame", t.read(0x0203F602, 16), "unk_26 %04X" % struct.unpack_from("<H", g, 0x26)[0],
                  "pal len", t.read(0x02035800 + 0x4D88, 16), "dispcnt %04X" % t.read(0x04000000, 16))
            for po, lo, tile in PARTS:
                src, ln = struct.unpack_from("<I", g, po)[0], struct.unpack_from("<H", g, lo)[0]
                if not src or not ln:
                    print("   part tile %3d: none" % tile)
                    continue
                a = t.mem(src, ln)
                b = t.mem(0x06010000 + (0x380 + tile) * 32, ln)
                print("   part tile %3d: src %08X len 0x%X, bytes differing in her window: %d, non-zero in source: %d"
                      % (tile, src, ln, sum(1 for i in range(ln) if a[i] != b[i]), sum(1 for x in a if x)))
    finally:
        t.close()


if __name__ == "__main__":
    main()
