#!/usr/bin/env python3
"""Scratch: a contact sheet of PNG screenshots (stdlib only): sheet.py OUT.png COLS FILE..."""
import struct
import sys
import zlib


def load(p):
    b = open(p, "rb").read()
    pos, idat = 8, b""
    while pos < len(b):
        n, t = struct.unpack(">I4s", b[pos:pos + 8])
        d = b[pos + 8:pos + 8 + n]
        if t == b"IHDR":
            w, h = struct.unpack(">II", d[:8])
        elif t == b"IDAT":
            idat += d
        pos += 12 + n
    raw = zlib.decompress(idat)
    return w, h, [raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h)]


def main():
    dst, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    ims = [load(f) for f in files]
    w, h = ims[0][0], ims[0][1]
    rows = (len(ims) + cols - 1) // cols
    out = bytearray()
    for r in range(rows):
        for y in range(h):
            out.append(0)
            for c in range(cols):
                i = r * cols + c
                out += ims[i][2][y] if i < len(ims) else bytes(w * 3)

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(dst, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * cols, h * rows, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(bytes(out), 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    main()
