"""Spike helper (soma-gfx): crop and enlarge a tracer PNG (filter-0 RGB, as sram_trace.bmp_to_png writes), stdlib only.
    python3 tools/spikes/soma-gfx/zoom.py IN.png OUT.png X0 Y0 X1 Y1 [SCALE]
"""
import struct
import sys
import zlib


def read_png(p):
    b = open(p, "rb").read()
    i, idat, w, h = 8, b"", 0, 0
    while i < len(b):
        n, t = struct.unpack(">I4s", b[i:i + 8])
        d = b[i + 8:i + 8 + n]
        if t == b"IHDR":
            w, h = struct.unpack(">II", d[:8])
        elif t == b"IDAT":
            idat += d
        i += 12 + n
    raw = zlib.decompress(idat)
    rows = [raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h)]
    return w, h, rows


def write_png(p, w, h, rows):
    raw = b"".join(b"\0" + r for r in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(p, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def main(src, dst, x0, y0, x1, y1, s=4):
    x0, y0, x1, y1, s = map(int, (x0, y0, x1, y1, s))
    w, h, rows = read_png(src)
    out = []
    for y in range(y0, y1):
        r = b"".join(rows[y][x * 3:x * 3 + 3] * s for x in range(x0, x1))
        out += [r] * s
    write_png(dst, (x1 - x0) * s, (y1 - y0) * s, out)


if __name__ == "__main__":
    main(*sys.argv[1:])
