#!/usr/bin/env python3 -I
"""Review R1: decode Fusion clipdata (RLE, two byte-planes) and print the block grid around chosen doors.
Prints clip values only as hex glyph map around a door (no ROM bytes written to disk beyond JSON summaries).
Usage: python3 -I fusion_clip.py <fusion.gba> area:door [area:door ...]
"""
import struct, sys
BASE = 0x08000000
F_DOOR_PTRS, F_ROOM_PTRS = 0x0879B894, 0x0879B8BC

def rle(rom, off, size):
    out = bytearray(size)
    for p in range(2):
        nb = rom[off]; off += 1
        i = p
        while True:
            if nb == 1:
                n = rom[off]; off += 1; rep = n & 0x80; n &= 0x7F
            else:
                n = (rom[off] << 8) | rom[off + 1]; off += 2; rep = n & 0x8000; n &= 0x7FFF
            if n == 0:
                break
            if rep:
                v = rom[off]; off += 1
                for _ in range(n):
                    if i < size: out[i] = v
                    i += 2
            else:
                for _ in range(n):
                    if i < size: out[i] = rom[off]
                    off += 1; i += 2
        if i != size + p and i != size + p - 0:
            pass
    return out

def room(rom, a, r):
    rp = struct.unpack_from("<I", rom, F_ROOM_PTRS - BASE + 4 * a)[0]
    e = rp + 0x3C * r - BASE
    f = struct.unpack_from("<BBBBBxxxIIIIIBBxxIBBxxIBBxxIBBBBBxH", rom, e)
    clip = f[8] - BASE
    w, h = rom[clip], rom[clip + 1]
    raw = rle(rom, clip + 2, w * h * 2)
    grid = [[struct.unpack_from("<H", raw, 2 * (y * w + x))[0] for x in range(w)] for y in range(h)]
    return w, h, grid

def door(rom, a, d):
    dp = struct.unpack_from("<I", rom, F_DOOR_PTRS - BASE + 4 * a)[0]
    return struct.unpack_from("<BBBBBBBbb", rom, dp + 12 * d - BASE)

def main():
    rom = open(sys.argv[1], "rb").read()
    for spec in sys.argv[2:]:
        a, d = map(int, spec.split(":"))
        typ, src, x0, x1, y0, y1, dst, xe, ye = door(rom, a, d)
        w, h, g = room(rom, a, src)
        print(f"== area {a} door {d} room {src} size {w}x{h} type 0x{typ:02X} trig x{x0}-{x1} y{y0}-{y1}")
        xs = range(max(0, x0 - 6), min(w, x1 + 7)); ys = range(max(0, y0 - 5), min(h, y1 + 6))
        print("     " + " ".join(f"{x:4d}" for x in xs))
        for y in ys:
            print(f"{y:4d} " + " ".join(("*" if x0 <= x <= x1 and y0 <= y <= y1 else " ") + f"{g[y][x]:03X}" for x in xs))

main()
