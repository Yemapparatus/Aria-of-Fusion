#!/usr/bin/env python3
"""title-screen spike: the lead's title art as the GBA would show it (the lead, 2026-11-15: "Can we make an
official looking title screen and menu UI now? I made this for you").

The art is a 1536 x 1024 picture; the screen is 240 x 160 (the same 3:2) with 15-bit colour (BGR555, 32 levels a
channel). This scales it down, quantises it to one palette of at most COLOURS colours (8bpp tiles: every 8x8 tile
may use any of them; the rest of the 256-entry BG palette is left for the text layer), counts the tiles it needs
after removing duplicates, and writes what the hardware would show, so the art can be judged before any of it is
built into the kernel:

    build/title-screen/title-gba.png       the converted screen, 1:1
    build/title-screen/title-gba-x3.png    the same, three times larger, nearest neighbour (what an emulator shows)
    build/title-screen/title-source-x3.png the source scaled to 240 x 160 with no colour limit, for comparison

    python3 tools/spikes/title-screen/convert.py ART [--colours N] [--dither]

Decoding uses GdkPixbuf through PyGObject (already on the lead's machine, with its WebP loader); nothing is
downloaded. The art is the lead's own: no ROM bytes are read or written here.
"""
import argparse
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "title-screen")
W, H = 240, 160
BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def load_scaled(path):
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pb = GdkPixbuf.Pixbuf.new_from_file(path)
    sc = pb.scale_simple(W, H, GdkPixbuf.InterpType.HYPER)
    n, rs, data = sc.get_n_channels(), sc.get_rowstride(), sc.get_pixels()
    return [[tuple(data[y * rs + x * n: y * rs + x * n + 3]) for x in range(W)] for y in range(H)], pb.get_width(), \
        pb.get_height()


def to15(px, dither):
    """8-bit RGB to 5-bit channels; with dither, a 4x4 ordered dither across one 5-bit step."""
    out = []
    for y, row in enumerate(px):
        r = []
        for x, (a, b, c) in enumerate(row):
            d = (BAYER4[y & 3][x & 3] + 0.5) / 16.0 - 0.5 if dither else 0.0
            r.append(tuple(max(0, min(31, int(v / 255.0 * 31 + 0.5 + d))) for v in (a, b, c)))
        out.append(r)
    return out


def dist(p, q):
    dr, dg, db = p[0] - q[0], p[1] - q[1], p[2] - q[2]
    return 3 * dr * dr + 4 * dg * dg + 2 * db * db


def median_cut(hist, k):
    boxes = [list(hist.items())]
    while len(boxes) < k:
        boxes.sort(key=lambda b: sum(n for _, n in b) * (len(b) > 1), reverse=True)
        b = boxes.pop(0)
        if len(b) < 2:
            boxes.append(b)
            break
        ch = max(range(3), key=lambda i: max(c[i] for c, _ in b) - min(c[i] for c, _ in b))
        b.sort(key=lambda e: e[0][ch])
        tot, acc, cut = sum(n for _, n in b), 0, 1
        for i, (_, n) in enumerate(b):
            acc += n
            if acc * 2 >= tot:
                cut = max(1, min(len(b) - 1, i + 1))
                break
        boxes += [b[:cut], b[cut:]]
    return [tuple(round(sum(c[i] * n for c, n in b) / sum(n for _, n in b)) for i in range(3)) for b in boxes if b]


def kmeans(hist, pal, rounds=6):
    for _ in range(rounds):
        acc = [[0, 0, 0, 0] for _ in pal]
        for c, n in hist.items():
            j = min(range(len(pal)), key=lambda i: dist(c, pal[i]))
            a = acc[j]
            a[0] += c[0] * n
            a[1] += c[1] * n
            a[2] += c[2] * n
            a[3] += n
        pal = [tuple(round(a[i] / a[3]) for i in range(3)) if a[3] else pal[j] for j, a in enumerate(acc)]
    return sorted(set(pal))


def rgb8(c):
    return tuple(v << 3 | v >> 2 for v in c)


def write_png(path, px, scale=1):
    h, w = len(px), len(px[0])
    rows = []
    for r in px:
        line = b"".join(bytes(p) * scale for p in r)
        rows.append((b"\x00" + line) * scale)

    def chunk(tag, d):
        return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("art")
    ap.add_argument("--colours", type=int, default=208)
    ap.add_argument("--dither", action="store_true")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    src, sw, sh = load_scaled(a.art)
    c15 = to15(src, a.dither)
    hist = {}
    for row in c15:
        for c in row:
            hist[c] = hist.get(c, 0) + 1
    pal = kmeans(hist, median_cut(hist, a.colours))
    near = {c: min(pal, key=lambda p: dist(c, p)) for c in hist}
    out = [[near[c] for c in row] for row in c15]
    tiles = {tuple(tuple(out[ty * 8 + y][tx * 8 + x] for x in range(8)) for y in range(8))
             for ty in range(H // 8) for tx in range(W // 8)}
    t = a.tag and "-" + a.tag
    write_png(os.path.join(OUT, "title-gba%s.png" % t), [[rgb8(c) for c in r] for r in out])
    write_png(os.path.join(OUT, "title-gba%s-x3.png" % t), [[rgb8(c) for c in r] for r in out], 3)
    write_png(os.path.join(OUT, "title-source-x3.png"), src, 3)
    print("source %dx%d -> %dx%d; %d distinct 15-bit colours before, %d in the palette; %d unique tiles of 600 "
          "(%d bytes at 8bpp)" % (sw, sh, W, H, len(hist), len(pal), len(tiles), len(tiles) * 64))


if __name__ == "__main__":
    sys.exit(main())
