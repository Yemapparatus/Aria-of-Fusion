"""SP-15 terrain-fit: helpers to read the live Aria room (layer metadata, collision) from a runner session.

Uses the soma-in-fusion spike's runner driver and control savestate (build/soma-in-fusion/aria-control.state).
Needs DIAMONDSOUL_DIR in the environment (read-only use of the lead's prebuilt runner). Prints numbers only.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "soma-in-fusion"))
from emu import Emu, AOS_ROM, OUT as SIF_OUT, PLAYER  # noqa: E402

# The runner splits commands on spaces, so the state is copied to a space-free path given by TF_STATE.
STATE = os.environ.get("TF_STATE", SIF_OUT + "/aria-control.state")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = ROOT + "/build/terrain-fit"
META_PTR = 0x0200A094      # layer-list entry 0 metadata (feasibility-samus-in-aria.md section 6)
COLL_RAM = 0x0200E0D0      # decompressed collision tileset when meta+2 bit 1
CAM = 0x0200A098           # BG1 camera x, y (16.16)
rom = open(AOS_ROM, "rb").read()


def u32(a):
    return struct.unpack_from("<I", rom, a - 0x08000000)[0]


class Room:
    def __init__(self, e):
        self.e = e
        self.meta = e.rd(META_PTR)
        m = self.meta - 0x08000000
        self.W, self.H, self.flags = rom[m], rom[m + 1], struct.unpack_from("<H", rom, m + 2)[0]
        self.tptr = u32(self.meta + 12)
        self.bw, self.bh = self.W * 8, self.H * 8
        self.tiles = struct.unpack_from("<%dH" % (self.bw * self.bh), rom, self.tptr - 0x08000000)
        self.ram_coll = bool(self.flags & 2)
        self.reload()

    def reload(self):
        n = (max(t & 0x3FFF for t in self.tiles) + 1) * 16
        if self.ram_coll:
            self.coll = bytearray(self.e.rb(COLL_RAM, n))
        else:
            c = u32(self.meta + 8) - 0x08000000
            self.coll = bytearray(rom[c:c + n])

    def cell(self, cx, cy):
        if cx < 0 or cy < 0 or cx >= self.bw * 4 or cy >= self.bh * 4:
            return 3
        t = self.tiles[(cx >> 2) + (cy >> 2) * self.bw]
        idx = t & 0x3FFF
        if not idx:
            return 0
        sx, sy = cx & 3, cy & 3
        if t & 0x4000:
            sx = 3 - sx
        if t & 0x8000:
            sy = 3 - sy
        return self.coll[(idx - 1) * 16 + sx + 4 * sy]


def pos(e):
    sx, sy = struct.unpack("<ii", e.rb(PLAYER + 0x40, 8))
    cx, cy = struct.unpack("<ii", e.rb(CAM, 8))
    return (sx + cx) / 65536, (sy + cy) / 65536
