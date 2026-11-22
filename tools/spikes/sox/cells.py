#!/usr/bin/env python3
"""Lane SX (docs/design/m14-sox.md 5.6): the cells of Aria's common frame set that the soul (animation 6), its burst
(animation 12) and its sparkle (particle kind 8) draw, read from the user's Aria ROM: each animation's entries (frame,
frames shown), each frame's parts (place, cell, size, flips) and the distinct cells, with the colour indices each cell
uses. Prints structure only (places, sizes, counts, indices), no ROM bytes.

    python3 tools/spikes/sox/cells.py
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import projconfig  # noqa: E402

BASE = 0x08000000
FRAMES = 0x0820ED60                     # the common frame set (cvaos sub_0803B924's)
SHEET = 0x081C15F8                      # the common sheet past its 4-byte header: 16 tiles a row
PARTICLES = 0x085251A8                  # particle kinds, 8 B, +4 the animation


def main():
    rom = open(projconfig.path(projconfig.load(), "ARIA_ROM"), "rb").read()
    u32 = lambda a: struct.unpack_from("<I", rom, a - BASE)[0]
    frames_tab = u32(FRAMES + 4)
    anims_tab = u32(FRAMES + 0xC)
    anims = {"soul": u32(anims_tab + 4 * 6), "burst": u32(anims_tab + 4 * 12), "spark": u32(PARTICLES + 8 * 8 + 4)}
    cells = {}
    for name, a in anims.items():
        n = struct.unpack_from("<H", rom, a - BASE)[0]
        flags = struct.unpack_from("<H", rom, a - BASE + 2)[0]
        ents = [(rom[a - BASE + 4 + 4 * i], rom[a - BASE + 5 + 4 * i]) for i in range(n)]
        print(name, "entries", n, "flags 0x%X" % flags, "total frames", sum(d for _, d in ents))
        print("  ", ents)
        for f in sorted(set(e[0] for e in ents)):
            fr = frames_tab + 16 * f
            np_, pp = rom[fr - BASE + 5], u32(fr + 12)
            parts = []
            for j in range(np_):
                p = rom[pp - BASE + 12 * j: pp - BASE + 12 * j + 12]
                x, y = struct.unpack_from("<bb", p, 0)
                parts.append((x, y, p[4], p[5], p[6], p[7], p[10]))
                key = (p[4], p[5], p[6], p[7])
                cells.setdefault(key, set()).add(name)
            print("   frame", f, "parts (x, y, sx, sy, w, h, flip)", parts)
    print("distinct cells", len(cells))
    tiles = 0
    for (sx, sy, w, h), who in sorted(cells.items()):
        used = set()
        for ty in range(h // 8):
            for tx in range(w // 8):
                o = SHEET - BASE + 32 * (((sy >> 3) + ty) * 16 + (sx >> 3) + tx)
                for b in rom[o:o + 32]:
                    used.add(b & 15)
                    used.add(b >> 4)
        tiles += (w // 8) * (h // 8)
        print("  cell", (sx, sy, w, h), sorted(who), "colours", sorted(used - {0}))
    print("tiles (one copy each)", tiles)


if __name__ == "__main__":
    main()
