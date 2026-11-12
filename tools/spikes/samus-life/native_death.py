#!/usr/bin/env python3
"""Scratch: Fusion's own death of Samus on the station (energy written to 0 in sector 1's west tube room), frame by
frame: her OAM entries (Fusion's gOamData), pose, the echo state, gMainGameMode. The reference for her death in the
castle (docs/design/m4-samus-life.md). Screenshots under build/samus-life/native-death/."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
import sram_trace as T  # noqa: E402


def ents(b, n):
    out = []
    for i in range(n):
        a0, a1, a2 = struct.unpack_from("<HHH", b, i * 8)
        out.append("%04X.%04X.%04X" % (a0, a1, a2))
    return " ".join(out)


def main():
    out = os.path.join(ROOT, "build", "samus-life", "native-death")
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(ROOT, "build", "samus-life", "work"))
    img, info = C.build_variant("samus-life-native", units="all", cold_boot_arrival="fusion:s1-west-tube")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.cmd("reset")
        t.run(240)
        t.write(0x03001310, 16, 0)
        for f in range(int(sys.argv[1]) if len(sys.argv) > 1 else 300):
            t.run(1)
            n = t.read(0x030011EE, 8)
            pose = t.read(0x03001245, 8)
            mode = t.read(0x03000BDE, 16)
            if f < 12 or f % 12 == 0 or mode == 8:
                print(f, "pose", pose, "mode", mode, t.read(0x03000BE0, 16), "n", n, "x", t.read(0x0300125A, 16),
                      "echo", "%08X" % t.read(0x030012E4), "sb", t.read(0x0300124A, 8), "frm", t.read(0x03001266, 8),
                      "ls", t.read(0x030012D8, 8), "row", t.read(0x030012DA, 8), "cnt", t.read(0x03001253, 8))
                print("    ", ents(t.mem(0x03000DE8, 8 * 8), min(n, 8)))
            if f % 24 == 0:
                t.shot(os.path.join(out, "f%03d.png" % f))
            if mode == 8:
                break
    finally:
        t.close()


if __name__ == "__main__":
    main()
