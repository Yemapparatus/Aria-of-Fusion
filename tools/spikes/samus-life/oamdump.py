#!/usr/bin/env python3
"""Scratch: Aria's OAM shadow and the hardware OAM, frame by frame, around the start of Samus's death in the castle
(docs/design/m4-samus-life.md). Prints the first entries of both for a few frames."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks.samus_in_aria import EQ, _image, choose, unit_symbol, wait_her  # noqa: E402
import sram_trace as T  # noqa: E402


def ents(b, n=14):
    out = []
    for i in range(n):
        a0, a1, a2 = struct.unpack_from("<HHH", b, i * 8)
        out.append("%04X.%04X.%04X" % (a0, a1, a2))
    return " ".join(out)


def main():
    C.set_out(os.path.join(ROOT, "build", "samus-life", "work"))
    img, info = _image(None, "samus-life-probe")
    upd = unit_symbol(info, "samus", "sm_update")
    t = T.Tracer(img, os.path.join(ROOT, "build", "samus-life", "oamdump-tmp"))
    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        choose(t, 0)
        wait_her(t, upd)
        t.run(60)
        for f in range(-2, int(sys.argv[1]) if len(sys.argv) > 1 else 8):
            if f == 0:
                t.write(EQ, 16, 0)
            t.run(1)
            print(f, "dying", t.read(0x0203F600, 8), "n", t.read(0x0203B014, 8), "i0", t.read(0x0203B0B5, 8),
                  "ns", t.read(0x0203B0B6, 8), "x", t.read(0x02035800 + 0x1244 + 0x16, 16),
                  "y", t.read(0x02035800 + 0x1244 + 0x18, 16), "pose", t.read(0x02035800 + 0x1245, 8),
                  "xv", t.read(0x02035800 + 0x1244 + 0x1A, 16), "yv", t.read(0x02035800 + 0x1244 + 0x1C, 16),
                  "bg1x", t.read(0x02035800 + 0x1228, 16), "cam", t.read(0x0200A09A, 16), "frm", t.read(0x02035800 + 0x1244 + 0x22, 8),
                  "ls", t.read(0x02035800 + 0x12D8, 8), "row", t.read(0x02035800 + 0x12DA, 8), "cnt", t.read(0x02035800 + 0x1244 + 0xF, 8),
                  "anim", t.read(0x02035800 + 0x12D8, 8), "mode", t.read(0x02035800 + 0xBDE, 16),
                  t.read(0x02035800 + 0xBE0, 16))
            print("   shadow", ents(t.mem(0x03000C58, 14 * 8)))
            print("   oam   ", ents(t.mem(0x07000000, 14 * 8)))
    finally:
        t.close()


if __name__ == "__main__":
    main()
