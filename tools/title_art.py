#!/usr/bin/env python3
"""The title art: the lead's picture as the data the kernel's screen draws (docs/design/m6-title-screen.md).

The picture (art/title.json "screen": a 240 x 160 RGB PNG, the lead's art scaled to the GBA's screen by `prepare`)
becomes one blob that tools/build_combined.py places at the start of layout.json region "front_art" in every
front-end image, and src/kernel/front.c draws from:

  0x00 u32  magic "AOFT"            0x04 u16 version (1)        0x06 u16 colours (n, at most 256 - first)
  0x08 u16  first palette entry      0x0A u16 tiles (600)        0x0C u8[4] box: x, y, w, h in tiles
  0x10 u32  offset of the palette    (n BGR555 words: BG palette entries first .. first + n - 1)
  0x14 u32  offset of the tiles      (600 8bpp tiles, 64 bytes each, in screen order: tile i is column i % 30,
                                      row i / 30; every pixel an entry in first .. first + n - 1, never 0)
  0x18 u32  offset of the box tiles  (w * h tiles, row by row: the PRESS START box without PRESS START)
  0x1C u32  size of the blob

The box (art/title.json "press_start_box", pixels) is filled, in the box tiles only, with the mean of a vertical and
a horizontal blend of the pixels around it, so the screen can blink PRESS START by swapping the box's map entries
and the file menu can show the art without it. Colours: median cut, then k-means, over 15-bit colours, with no
dither; deterministic. Entries 0-63 are left to the screen's 4bpp text and panels.

    python3 tools/title_art.py prepare SRC     scale the lead's picture to 240 x 160 (needs GdkPixbuf: PyGObject)
    python3 tools/title_art.py build [OUT]     the blob (stdlib only), and its facts
    python3 tools/title_art.py preview [--off] [--dim N] OUT.png [--zoom Z]   what the screen shows, from the blob
No ROM bytes are read or written here: the art is the lead's own (THIRD-PARTY.md).
"""
import argparse
import hashlib
import json
import os
import struct
import sys
import zlib

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CONFIG = os.path.join(ROOT, "art", "title.json")
W, H = 240, 160
MAGIC, VERSION = 0x54464F41, 1              # "AOFT"
HEADER = 0x20
TOOL_VERSION = 1                            # bump when the conversion changes (the cache key)


class ArtError(Exception):
    pass


# ---------------------------------------------------------------- PNG (stdlib)

def read_png(path):
    """8-bit RGB or RGBA, not interlaced -> (w, h, rows of (r, g, b))."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ArtError("%s is not a PNG" % path)
    pos, idat, ihdr = 8, b"", None
    while pos < len(data):
        n, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if tag == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif tag == b"IDAT":
            idat += body
        pos += 12 + n
    w, h, depth, ctype, _, _, interlace = ihdr
    if depth != 8 or ctype not in (2, 6) or interlace:
        raise ArtError("%s: only 8-bit RGB/RGBA, not interlaced (depth %d, type %d)" % (path, depth, ctype))
    bpp = 3 if ctype == 2 else 4
    raw, stride, prev, rows, i = zlib.decompress(idat), w * bpp, bytearray(w * bpp), [], 0
    for _ in range(h):
        f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append([tuple(line[x * bpp:x * bpp + 3]) for x in range(w)])
        prev = line
    return w, h, rows


def write_png(path, rows, zoom=1):
    h, w = len(rows), len(rows[0])
    raw = b"".join((b"\x00" + b"".join(bytes(p) * zoom for p in r)) * zoom for r in rows)

    def chunk(tag, d):
        return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d) & 0xFFFFFFFF)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * zoom, h * zoom, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- colours

def dist(p, q):
    dr, dg, db = p[0] - q[0], p[1] - q[1], p[2] - q[2]
    return 3 * dr * dr + 4 * dg * dg + 2 * db * db


def median_cut(hist, k):
    boxes = [sorted(hist.items())]
    while len(boxes) < k:
        boxes.sort(key=lambda b: (sum(n for _, n in b) * (len(b) > 1), b[0][0]), reverse=True)
        b = boxes.pop(0)
        if len(b) < 2:
            boxes.append(b)
            break
        ch = max(range(3), key=lambda i: max(c[i] for c, _ in b) - min(c[i] for c, _ in b))
        b.sort(key=lambda e: (e[0][ch], e[0]))
        tot, acc, cut = sum(n for _, n in b), 0, 1
        for i, (_, n) in enumerate(b):
            acc += n
            if acc * 2 >= tot:
                cut = max(1, min(len(b) - 1, i + 1))
                break
        boxes += [b[:cut], b[cut:]]
    return [tuple(round(sum(c[i] * n for c, n in b) / sum(n for _, n in b)) for i in range(3)) for b in boxes if b]


def kmeans(hist, pal, rounds=6):
    items = sorted(hist.items())
    for _ in range(rounds):
        acc = [[0, 0, 0, 0] for _ in pal]
        for c, n in items:
            j = min(range(len(pal)), key=lambda i: (dist(c, pal[i]), i))
            a = acc[j]
            a[0] += c[0] * n
            a[1] += c[1] * n
            a[2] += c[2] * n
            a[3] += n
        pal = [tuple(round(a[i] / a[3]) for i in range(3)) if a[3] else pal[j] for j, a in enumerate(acc)]
    return sorted(set(pal))


def nearest(c, pal):
    return min(range(len(pal)), key=lambda i: (dist(c, pal[i]), i))


def bgr555(c):
    return c[0] | c[1] << 5 | c[2] << 10


def rgb8(c):
    return tuple(v << 3 | v >> 2 for v in c)


# ---------------------------------------------------------------- the blob

def config(path=CONFIG):
    with open(path) as f:
        c = json.load(f)
    c["_dir"] = os.path.dirname(os.path.abspath(path))
    return c


def screen_path(cfg):
    return os.path.normpath(os.path.join(ROOT, cfg["screen"]))


def convert(cfg):
    """(blob, facts) from the configured 240 x 160 picture."""
    w, h, rows = read_png(screen_path(cfg))
    if (w, h) != (W, H):
        raise ArtError("%s is %d x %d, not %d x %d: run `title_art.py prepare`" % (cfg["screen"], w, h, W, H))
    first, n = int(cfg["first_entry"]), int(cfg["colours"])
    if not 1 <= first <= 255 or n < 2 or first + n > 256:
        raise ArtError("first_entry %d and colours %d do not fit a 256-entry palette" % (first, n))
    c15 = [[tuple(int(v / 255.0 * 31 + 0.5) for v in p) for p in r] for r in rows]
    hist = {}
    for r in c15:
        for c in r:
            hist[c] = hist.get(c, 0) + 1
    pal = kmeans(hist, median_cut(hist, n))
    near = {c: nearest(c, pal) for c in hist}
    q = [[near[c] for c in r] for r in c15]
    x0, y0, x1, y1 = cfg["press_start_box"]
    if not (0 < x0 < x1 < W and 0 < y0 < y1 < H):
        raise ArtError("press_start_box %r must lie inside the screen with a pixel around it" % (cfg["press_start_box"],))
    off = [r[:] for r in q]
    for y in range(y0, y1):
        for x in range(x0, x1):
            tv, th = (y - y0 + 1) / (y1 - y0 + 1), (x - x0 + 1) / (x1 - x0 + 1)
            a, b, l, rr = pal[q[y0 - 1][x]], pal[q[y1][x]], pal[q[y][x0 - 1]], pal[q[y][x1]]
            c = tuple(round(((a[i] + (b[i] - a[i]) * tv) + (l[i] + (rr[i] - l[i]) * th)) / 2) for i in range(3))
            off[y][x] = nearest(c, pal)
    bx, by, bw, bh = x0 // 8, y0 // 8, (x1 - 1) // 8 - x0 // 8 + 1, (y1 - 1) // 8 - y0 // 8 + 1

    def tile(img, tx, ty):
        return bytes(first + img[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8))
    tiles = b"".join(tile(q, i % 30, i // 30) for i in range(600))
    box = b"".join(tile(off, bx + i % bw, by + i // bw) for i in range(bw * bh))
    palb = b"".join(struct.pack("<H", bgr555(c)) for c in pal)
    o_pal = HEADER
    o_tiles = (o_pal + len(palb) + 3) & ~3
    o_box = o_tiles + len(tiles)
    size = o_box + len(box)
    blob = bytearray(size)
    struct.pack_into("<IHHHHBBBBIIII", blob, 0, MAGIC, VERSION, len(pal), first, 600, bx, by, bw, bh,
                     o_pal, o_tiles, o_box, size)
    blob[o_pal:o_pal + len(palb)] = palb
    blob[o_tiles:o_box] = tiles
    blob[o_box:size] = box
    facts = {"colours": len(pal), "distinct_15bit_colours_in": len(hist), "first_entry": first, "tiles": 600,
             "unique_tiles": len({tiles[i:i + 64] for i in range(0, len(tiles), 64)}),
             "box_tiles": [bx, by, bw, bh], "bytes": size}
    return bytes(blob), facts


def cache_key(cfg):
    h = hashlib.sha1()
    h.update(open(screen_path(cfg), "rb").read())
    h.update(json.dumps({k: v for k, v in cfg.items() if not k.startswith("_") and "comment" not in k},
                        sort_keys=True).encode())
    h.update(b"tool %d" % TOOL_VERSION)
    return h.hexdigest()


def blob(cache_dir=None, cfg_path=CONFIG):
    """The blob, from the cache under build/ when the picture, the settings and this tool are unchanged."""
    cfg = config(cfg_path)
    cache_dir = cache_dir or os.path.join(ROOT, "build", "title-art")
    key = cache_key(cfg)
    path = os.path.join(cache_dir, key + ".bin")
    if os.path.isfile(path) and os.path.isfile(path + ".json"):
        with open(path + ".json") as f:
            return open(path, "rb").read(), json.load(f)
    b, facts = convert(cfg)
    facts["sha1"] = hashlib.sha1(b).hexdigest()
    os.makedirs(cache_dir, exist_ok=True)
    with open(path, "wb") as f:
        f.write(b)
    with open(path + ".json", "w") as f:
        json.dump(facts, f, indent=1)
    return b, facts


def parse(b):
    magic, ver, n, first, ntiles, bx, by, bw, bh, o_pal, o_tiles, o_box, size = struct.unpack_from(
        "<IHHHHBBBBIIII", b, 0)
    if magic != MAGIC or ver != VERSION or size > len(b):
        raise ArtError("not a title-art blob")
    pal = [struct.unpack_from("<H", b, o_pal + 2 * i)[0] for i in range(n)]
    return {"colours": n, "first": first, "tiles": ntiles, "box": (bx, by, bw, bh), "palette": pal,
            "tile_bytes": b[o_tiles:o_tiles + 64 * ntiles], "box_bytes": b[o_box:o_box + 64 * bw * bh]}


def render(b, box_on=True, dim=16):
    """What BG1 shows, as rows of 8-bit RGB: the screen's tiles with the box on or off and the palette scaled by
    dim/16 (the kernel's own scaling: each 5-bit channel times dim, shifted right by 4)."""
    a = parse(b)
    pal = {a["first"] + i: c for i, c in enumerate(a["palette"])}
    bx, by, bw, bh = a["box"]
    rows = [[None] * W for _ in range(H)]
    for ty in range(20):
        for tx in range(30):
            if not box_on and bx <= tx < bx + bw and by <= ty < by + bh:
                t = a["box_bytes"][((ty - by) * bw + tx - bx) * 64:][:64]
            else:
                t = a["tile_bytes"][(ty * 30 + tx) * 64:][:64]
            for y in range(8):
                for x in range(8):
                    c = pal[t[y * 8 + x]]
                    c5 = (c & 31, c >> 5 & 31, c >> 10 & 31)
                    rows[ty * 8 + y][tx * 8 + x] = rgb8(tuple(v * dim >> 4 for v in c5))
    return rows


# ---------------------------------------------------------------- authoring

def prepare(src, cfg_path=CONFIG):
    """The lead's picture scaled to 240 x 160 (GdkPixbuf's HYPER filter: area-averaging), as art/title.json's
    "screen" PNG. Only needed when the picture changes; the build itself reads the PNG with the stdlib."""
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pb = GdkPixbuf.Pixbuf.new_from_file(src)
    if pb.get_width() * H != pb.get_height() * W:
        raise ArtError("%s is %d x %d, not 3:2" % (src, pb.get_width(), pb.get_height()))
    sc = pb.scale_simple(W, H, GdkPixbuf.InterpType.HYPER)
    n, rs, data = sc.get_n_channels(), sc.get_rowstride(), sc.get_pixels()
    rows = [[tuple(data[y * rs + x * n:y * rs + x * n + 3]) for x in range(W)] for y in range(H)]
    out = screen_path(config(cfg_path))
    write_png(out, rows)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("src")
    p = sub.add_parser("build")
    p.add_argument("out", nargs="?")
    p = sub.add_parser("preview")
    p.add_argument("out")
    p.add_argument("--off", action="store_true", help="the box without PRESS START")
    p.add_argument("--dim", type=int, default=16)
    p.add_argument("--zoom", type=int, default=3)
    a = ap.parse_args()
    try:
        if a.cmd == "prepare":
            print(prepare(a.src))
        elif a.cmd == "build":
            b, facts = blob()
            if a.out:
                with open(a.out, "wb") as f:
                    f.write(b)
            print(json.dumps(facts, indent=1))
        else:
            b, _ = blob()
            write_png(a.out, render(b, not a.off, a.dim), a.zoom)
            print(a.out)
    except ArtError as e:
        raise SystemExit("title_art: %s" % e)


if __name__ == "__main__":
    main()
