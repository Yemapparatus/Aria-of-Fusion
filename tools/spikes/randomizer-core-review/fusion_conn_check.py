#!/usr/bin/env python3 -I
"""Review checks on Fusion area connections (counts and facings only, no ROM bytes printed).
Usage: python3 -I fusion_conn_check.py <fusion.gba>"""
import struct, sys
BASE = 0x08000000
rom = open(sys.argv[1], "rb").read()
ptrs = struct.unpack_from("<7I", rom, 0x79B894)
AREAS = ["MD", "S1", "S2", "S3", "S4", "S5", "S6"]
# sEventBasedConnections without the 64 cap
off, n = 0x3C8C68, 0
while rom[off] != 0xFF and n < 1000:
    n += 1; off += 4
print("sEventBasedConnections entries before first 0xFF (no cap):", n)
# area connections: facing via xExit sign, room
off = 0x3C8B90
conns = []
while rom[off] != 0xFF:
    conns.append(tuple(rom[off:off+3])); off += 3
print("sAreaConnections", len(conns))
facing = {}
for (sa, sd, da) in conns:
    rec = ptrs[sa] - BASE + 12 * sd
    typ, room, x0, x1, y0, y1, dst, xe, ye = struct.unpack_from("<BBBBBBBbb", rom, rec)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    shape = "vertical-ish(w>h)" if w > h else ("horizontal-ish(h>w)" if h > w else "square")
    print(f"{AREAS[sa]} door {sd:3d} room {room:3d} type {typ & 0xF} -> {AREAS[da]} dstDoor {dst:3d} "
          f"trigger {w}x{h} {shape} xExit {xe:+d} yExit {ye:+d}")
