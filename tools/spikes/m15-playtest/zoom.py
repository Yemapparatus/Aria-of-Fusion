"""Spike helper (lane PC): crop a picture of the runner and scale it up, to look at a few tiles.

    python3 tools/spikes/m15-playtest/zoom.py IN.png OUT.png X0 Y0 X1 Y1 [SCALE]
"""
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks.handover import png_pixels  # noqa: E402


def write_png(path, w, h, rgb):
    raw = b"".join(b"\0" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def main():
    src, dst = sys.argv[1], sys.argv[2]
    x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
    k = int(sys.argv[7]) if len(sys.argv) > 7 else 6
    w, _, px = png_pixels(src)
    out = bytearray()
    for y in range(y0, y1):
        row = bytearray()
        for x in range(x0, x1):
            row += bytes(px[(y * w + x) * 3:(y * w + x) * 3 + 3]) * k
        out += row * k
    write_png(dst, (x1 - x0) * k, (y1 - y0) * k, out)


if __name__ == "__main__":
    main()
