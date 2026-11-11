"""Crop and enlarge a tracer PNG (8-bit RGB, filter 0 rows, as sram_trace.bmp_to_png writes them). Stdlib only.

    python3 tools/spikes/samus-gfx/zoom.py SRC.png DST.png X Y W H K
"""
import struct
import sys
import zlib


def main():
    src, dst = sys.argv[1], sys.argv[2]
    x0, y0, w0, h0, k = map(int, sys.argv[3:8])
    b = open(src, "rb").read()
    i, idat, W = 8, b"", 0
    while i < len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        t, d = b[i + 4:i + 8], b[i + 8:i + 8 + n]
        if t == b"IHDR":
            W = struct.unpack(">I", d[:4])[0]
        if t == b"IDAT":
            idat += d
        i += 12 + n
    raw, st = zlib.decompress(idat), W * 3 + 1
    out = bytearray()
    for y in range(y0, y0 + h0):
        row = bytearray()
        for x in range(x0, x0 + w0):
            row += raw[y * st + 1 + x * 3:y * st + 4 + x * 3] * k
        for _ in range(k):
            out += b"\0" + row

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(dst, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w0 * k, h0 * k, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(out))) + chunk(b"IEND", b""))


if __name__ == "__main__":
    main()
