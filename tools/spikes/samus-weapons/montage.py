#!/usr/bin/env python3
"""samus-weapons spike: several tracer screenshots (the PNGs sram_trace.bmp_to_png writes: 8-bit RGB, filter 0) in
one picture, in a grid, each scaled by --scale (nearest), so that a set of moments can be looked at together.

  python3 tools/spikes/samus-weapons/montage.py OUT.png [--cols N] [--scale S] A.png B.png ...
"""
import struct
import sys
import zlib


def load(path):
    b = open(path, "rb").read()
    pos, w, h, idat = 8, 0, 0, b""
    while pos < len(b):
        n, t = struct.unpack_from(">I4s", b, pos)
        d = b[pos + 8:pos + 8 + n]
        if t == b"IHDR":
            w, h = struct.unpack_from(">II", d)
        elif t == b"IDAT":
            idat += d
        pos += 12 + n
    raw = zlib.decompress(idat)
    rows = [raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h)]
    return w, h, rows


def main(argv):
    out, cols, scale, files = argv[0], 3, 2, []
    i = 1
    while i < len(argv):
        if argv[i] == "--cols":
            cols = int(argv[i + 1]); i += 2
        elif argv[i] == "--scale":
            scale = int(argv[i + 1]); i += 2
        else:
            files.append(argv[i]); i += 1
    pics = [load(f) for f in files]
    w, h = pics[0][0], pics[0][1]
    gap = 4
    nrows = (len(pics) + cols - 1) // cols
    W, H = cols * (w * scale + gap), nrows * (h * scale + gap)
    canvas = [bytearray(b"\x40\x00\x40" * W) for _ in range(H)]
    for k, (pw, ph, rows) in enumerate(pics):
        ox, oy = (k % cols) * (w * scale + gap), (k // cols) * (h * scale + gap)
        for y in range(ph):
            line = bytearray()
            r = rows[y]
            for x in range(pw):
                line += r[x * 3:x * 3 + 3] * scale
            for s in range(scale):
                canvas[oy + y * scale + s][ox * 3:ox * 3 + len(line)] = line
    raw = b"".join(b"\x00" + bytes(r) for r in canvas)

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    open(out, "wb").write(png)


if __name__ == "__main__":
    main(sys.argv[1:])
