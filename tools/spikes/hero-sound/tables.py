#!/usr/bin/env python3
"""hero-sound spike: the sound tables both hero units read at run time, decoded from the user's ROMs.

    python3 tools/spikes/hero-sound/tables.py [fusion ids ...]

Prints addresses and small integers only (no ROM bytes are stored). Vanilla addresses.
  Fusion sMusicTrackDataRom 0x080A8CDC (8 x 12 B), sSoundDataEntries 0x080A8D3C (8 B per id).
  Aria gMPlayTable 0x0827CCD8 (8 x 12 B), gSongTable 0x0827CD38 (8 B per id)."""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import projconfig  # noqa: E402

BASE = 0x08000000


class Rom:
    def __init__(self, key):
        with open(projconfig.path(projconfig.load(), key), "rb") as fh:
            self.b = fh.read()

    def u8(self, a): return self.b[a - BASE]
    def u16(self, a): return struct.unpack_from("<H", self.b, a - BASE)[0]
    def u32(self, a): return struct.unpack_from("<I", self.b, a - BASE)[0]


def header(rom, h):
    return {"tracks": rom.u8(h), "blocks": rom.u8(h + 1), "prio": rom.u8(h + 2), "reverb": rom.u8(h + 3),
            "voices": rom.u32(h + 4)}


def main(argv):
    f, a = Rom("FUSION_ROM"), Rom("ARIA_ROM")
    print("Fusion groups (sMusicTrackDataRom): track RAM, variables RAM, max tracks, priority-check flag")
    for g in range(8):
        e = 0x080A8CDC + 12 * g
        print("  %d  0x%08X 0x%08X  %2d  %d" % (g, f.u32(e), f.u32(e + 4), f.u16(e + 8), f.u16(e + 10)))
    print("Aria players (gMPlayTable): info RAM, tracks RAM, track count")
    for p in range(8):
        e = 0x0827CCD8 + 12 * p
        print("  %d  0x%08X 0x%08X  %d" % (p, a.u32(e), a.u32(e + 4), a.u8(e + 8)))
    ids = [int(x, 0) for x in argv] or list(range(0x64, 0x100))
    print("Fusion ids: header, group, tracks, priority, reverb")
    for i in ids:
        e = 0x080A8D3C + 8 * i
        h = f.u32(e)
        d = header(f, h)
        print("  0x%02X  0x%08X  g%d  t%d  p%3d  r0x%02X" % (i, h, f.u16(e + 4), d["tracks"], d["prio"], d["reverb"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
