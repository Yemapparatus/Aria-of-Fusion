#!/usr/bin/env python3
"""samus-water spike: a map of one castle room's collision cells around a box, read from the user's vanilla Aria ROM
the way the game's lookup does (layer reading copied from tools/spikes/samus-collision/aria_rooms.py, our own code).
Prints one character per 8 px cell: '.' air, '#' solid, '-' one-way floor, '~' water, '/' slope, '?' other; and the
water cells' rows. No ROM bytes are printed or written. Research only.

    python3 tools/spikes/samus-water/room_cells.py SECTOR ROOM [X0 Y0 X1 Y1]   # room pixels
"""
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

rom = open(projconfig.path(projconfig.load(), "ARIA_ROM"), "rb").read()
B = 0x08000000
u8 = lambda a: rom[a - B]  # noqa: E731
u16 = lambda a: struct.unpack_from("<H", rom, a - B)[0]  # noqa: E731
u32 = lambda a: struct.unpack_from("<I", rom, a - B)[0]  # noqa: E731
SECTOR_TABLE_LIT = 0x08001990
DECOMP_SKIP = 4


def lz77(a):
    size = u32(a) >> 8
    out = bytearray()
    p = a - B + 4
    while len(out) < size:
        flags = rom[p]
        p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b0, b1 = rom[p], rom[p + 1]
                p += 2
                n, disp = (b0 >> 4) + 3, ((b0 & 0xF) << 8 | b1) + 1
                for _ in range(n):
                    out.append(out[-disp])
            else:
                out.append(rom[p])
                p += 1
    return bytes(out)


def cells_of(sector, room):
    hdr = u32(u32(u32(SECTOR_TABLE_LIT) + 4 * sector) + 4 * room)
    meta = u32(u32(hdr + 8) + 8)
    W, H, flags = u8(meta), u8(meta + 1), u16(meta + 2)
    cptr, tptr = u32(meta + 8), u32(meta + 12)
    coll = lz77(cptr) if flags & 2 else None
    cw, ch = (30 if W == 1 else W * 32), (26 if H == 1 else H * 32)

    def cell(cx, cy):
        cx, cy = max(0, min(cw - 1, cx)), max(0, min(ch - 1, cy))
        t = u16(tptr + 2 * ((cx >> 2) + (cy >> 2) * W * 8))
        idx = t & 0x3FFF
        if idx == 0:
            return coll[DECOMP_SKIP - 1] if coll else u8(cptr - 1)
        sx, sy = cx & 3, cy & 3
        if t & 0x4000:
            sx = 3 - sx
        if t & 0x8000:
            sy = 3 - sy
        o = (idx - 1) * 16 + sx + 4 * sy
        b = coll[DECOMP_SKIP + o] if coll else u8(cptr + o)
        if (b & 0xC0) and (t & 0x4000):
            b ^= 4
        return b
    return cw, ch, cell


def ch_of(b):
    if b & 0xC0:
        return "/"
    if b & 8:
        return "~" if not b & 3 else "W"
    return {0: ".", 3: "#", 1: "-"}.get(b, "?")


if __name__ == "__main__":
    sector, room = int(sys.argv[1]), int(sys.argv[2])
    cw, chh, cell = cells_of(sector, room)
    x0, y0, x1, y1 = [int(v) for v in sys.argv[3:7]] if len(sys.argv) >= 7 else (0, 0, cw * 8, chh * 8)
    print("room %d-%02d: %d x %d cells; x %d-%d, y %d-%d" % (sector, room, cw, chh, x0, x1, y0, y1))
    for cy in range(y0 // 8, y1 // 8):
        print("%4d %s" % (cy * 8, "".join(ch_of(cell(cx, cy)) for cx in range(x0 // 8, x1 // 8))))
    water = sorted({(cy) for cy in range(chh) for cx in range(cw) if cell(cx, cy) & 8})
    if water:
        print("water rows (y px): %d-%d" % (water[0] * 8, water[-1] * 8 + 7))
