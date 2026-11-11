#!/usr/bin/env python3
"""test-xsound: list foreign headers (reverb bit 7, track counts) from a built image. Prints numbers only.
usage: scan.py IMAGE"""
import struct, sys

img = open(sys.argv[1], "rb").read()
w = lambda a: struct.unpack_from("<I", img, a - 0x08000000)[0]
b = lambda a, n=4: img[a - 0x08000000:a - 0x08000000 + n]

def scan(name, table, count):
    rev, bytr = [], {}
    for i in range(count):
        h = w(table + 8 * i)
        if not (0x08000000 <= h < 0x0A000000):
            continue
        ntr, _, prio, rv = b(h)
        bytr.setdefault(ntr, []).append(i)
        if rv & 0x80:
            rev.append((i, ntr, prio, hex(rv)))
    print(name, "reverb-bit7 count", len(rev), "first", rev[:12])
    print(name, "track counts", {k: (len(v), v[:6]) for k, v in sorted(bytr.items())})

scan("aria-songs(for fusion host)", 0x08A7CD38, 495)
scan("fusion-sounds(for aria host)", 0x080A8D3C, 745)
for g in range(8):
    print("fusion group", g, "cap", w(0x080A8CDC + 12 * g + 8) & 0xFFFF)
for p in range(8):
    print("aria player", p, "tracks", w(0x08A7CCD8 + 12 * p + 8) & 0xFF)
