#!/usr/bin/env python3
"""Soma-combat spike, part 3: Soma's ground speed with and without a blue soul held (Black Panther candidate).

Loads the soma-in-fusion control savestate, writes the equipped blue soul byte (0x0201326A, aos-kb 2.2) and
MP, then holds RIGHT (and R, the default blue-soul button, ASSUMED) for 90 frames and samples the player's X
velocity (+0x48, 16.16) and room X. Under 5 s. Needs DIAMONDSOUL_DIR.
Usage: python3 -I tools/spikes/soma-combat/aria_panther.py [blue_id ...]
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "soma-in-fusion"))
from emu import Emu, AOS_ROM  # noqa: E402

PLAYER = 0x020004E4


def run(e, blue, keys):
    e.cmd("loadstate build/soma-in-fusion/aria-control.state")
    if blue is not None:
        e.wr(0x0201326A, 8, blue)
    e.wr(0x0201327C, 16, 200)   # MP
    xs, vs = [], []
    for f in range(90):
        r = e.cmd("step %s 1 0x%X 4 0x%X 4 0x0200A098 4" % (keys, PLAYER + 0x40, PLAYER + 0x48))
        reg = [bytes.fromhex(x["hex"] if isinstance(x, dict) else x) for x in r["regions"]]
        sx, = struct.unpack("<i", reg[0]); vx, = struct.unpack("<i", reg[1]); cx, = struct.unpack("<i", reg[2])
        xs.append((sx + cx) / 65536)
        vs.append(vx / 65536)
    return {"vmax": max(vs), "v_last": vs[-1], "dx_90f": xs[-1] - xs[0], "mp_left": e.rd(0x0201327C, 16)}


def main():
    os.chdir(ROOT)
    ids = [int(x) for x in sys.argv[1:]] or [3]
    e = Emu(AOS_ROM)
    try:
        print("walk", run(e, None, "RIGHT"))
        for b in ids:
            print("blue", b, "RIGHT+R", run(e, b, "RIGHT+R"))
    finally:
        e.close()


if __name__ == "__main__":
    main()
