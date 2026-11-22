#!/usr/bin/env python3
"""Death's Sickle's turned picture as Aria shows it, step by step (the lead's note of 2026-11-21, "The Death Sickle
sprite looks wrong"; docs/design/m8-soma-weapons.md 19).

    python3 tools/spikes/death-sickle/turns.py [WEAPON ...]

For every heavy weapon (class 1) asked for (default: all), every turn step t = 1 .. its life, facing left and right,
standing and crouched: Aria's OAM entries by the drawing model (tools/spikes/soma-weapons-draw/model.py, which
predict.py showed equal to Aria's OAM for the placed weapons), rasterized as the GBA shows a 32 x 32 affine entry
without double size (mGBA's sampling). Reports, per weapon: parts a frame, the picture's extent, how many of the
parts' 32 x 16 bands hold a pixel, and how many 8 x 8 tiles the whole picture covers on the best 8-pixel grid. Writes
PNGs of every step of the asked weapons under build/death-sickle/turns/ (the sheet read from the user's ROM; nothing
of it is committed).
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-weapons-draw"))
import model as M  # noqa: E402

ROOT = os.path.join(HERE, "..", "..", "..")
ROM = os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "Castlevania - Aria of Sorrow (USA).gba")
OUT = os.path.join(ROOT, "build", "death-sickle", "turns")


def texel(sheet, tx, ty, u, v):
    """Pixel (u, v) of the 32 x 32 part at sheet pixels (tx, ty)."""
    x, y = tx + u, ty + v
    b = sheet[(y >> 3) * 0x200 + (x >> 3) * 32 + (y & 7) * 4 + ((x & 7) >> 1)]
    return b >> 4 if x & 1 else b & 15


def raster(rom, wid, ents):
    """{(x, y): colour index} relative to his body's first part, the first entry in front; and each entry's bands."""
    sheet = M.sheet(rom, wid)
    px, bands = {}, []
    for shape, size, X, Y, _, _, (tx, ty), m in ents:
        w, h = M.dims(shape, size)
        pa, pb, pc, pd = m
        bb = [0, 0]
        for j in range(h):
            for i in range(w):
                dx, dy = i - w // 2, j - h // 2
                u, v = ((pa * dx + pb * dy) >> 8) + w // 2, ((pc * dx + pd * dy) >> 8) + h // 2
                if 0 <= u < w and 0 <= v < h:
                    c = texel(sheet, tx, ty, u, v)
                    if c:
                        px.setdefault((X + i, Y + j), c)
                        bb[j // 16] = 1
        bands.append(bb)
    return px, bands


def tiles_cover(px):
    """The fewest 8 x 8 tiles on an 8-pixel grid (any origin) holding every pixel."""
    best = None
    for ox in range(8):
        for oy in range(8):
            n = len({((x + ox) >> 3, (y + oy) >> 3) for x, y in px})
            best = n if best is None or n < best else best
    return best


def png(path, w, h, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def picture(px, pal, path, scale=3):
    x0, y0, W, H = -48, -72, 160, 144          # body-relative window: his cell is (0..63, 0..63)
    rgb = bytearray([40, 40, 48] * (W * H))
    for (x, y), c in px.items():
        if 0 <= x - x0 < W and 0 <= y - y0 < H:
            v = pal[2 * c] | pal[2 * c + 1] << 8
            o = ((y - y0) * W + (x - x0)) * 3
            rgb[o:o + 3] = bytes([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3])
    for k in range(64):                         # his body's cell, outlined
        for (x, y) in ((k, 0), (k, 63), (0, k), (63, k)):
            o = ((y - y0) * W + (x - x0)) * 3
            if rgb[o:o + 3] == bytes([40, 40, 48]):
                rgb[o:o + 3] = bytes([90, 90, 100])
    big = bytearray()
    for y in range(H * scale):
        row = rgb[(y // scale) * W * 3:(y // scale + 1) * W * 3]
        big += b"".join(row[x * 3:x * 3 + 3] * scale for x in range(W))
    png(path, W * scale, H * scale, big)


def sheet_png(rom, wid, path, scale=4):
    """The weapon's whole sheet (128 x 32) in its palette, and each part's opaque extent."""
    sheet, pal = M.sheet(rom, wid), M.palette(rom, wid)
    px = {(x, y): texel(sheet, 0, 0, x, y) for x in range(128) for y in range(32)}
    rgb = bytearray([40, 40, 48] * (128 * 32))
    for (x, y), c in px.items():
        if c:
            v = pal[2 * c] | pal[2 * c + 1] << 8
            rgb[(y * 128 + x) * 3:(y * 128 + x) * 3 + 3] = bytes([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3])
    big = bytearray()
    for y in range(32 * scale):
        row = rgb[(y // scale) * 128 * 3:(y // scale + 1) * 128 * 3]
        big += b"".join(row[x * 3:x * 3 + 3] * scale for x in range(128))
    png(path, 128 * scale, 32 * scale, big)
    for tx in range(0, 128, 32):
        o = [(x - tx, y) for (x, y), c in px.items() if c and tx <= x < tx + 32]
        if o:
            print("  part at tx %3d: opaque x %d..%d, y %d..%d, %d pixels" % (
                tx, min(a for a, _ in o), max(a for a, _ in o), min(b for _, b in o), max(b for _, b in o), len(o)))


def main():
    rom = open(ROM, "rb").read()
    ask = [int(a) for a in sys.argv[1:]]
    os.makedirs(OUT, exist_ok=True)
    for wid in ask:
        sheet_png(rom, wid, os.path.join(OUT, "%d-sheet.png" % wid))
    for wid in range(59):
        rec = M.record(rom, wid)
        if rec[8] != 1 or (ask and wid not in ask):
            continue
        life = rom[M.LIFE - M.B + rec[0x16]]
        worst = {"parts": 0, "bands": 0, "tiles": 0, "w": 0, "h": 0}
        for left in (True, False):
            for crouch in (False, True):
                for s in range(1, life):
                    ents = M.predict(rom, wid, s, left, crouch, 99)
                    if not ents:
                        continue
                    px, bands = raster(rom, wid, ents)
                    xs, ys = [x for x, _ in px], [y for _, y in px]
                    worst["parts"] = max(worst["parts"], len(ents))
                    worst["bands"] = max(worst["bands"], sum(map(sum, bands)))
                    worst["tiles"] = max(worst["tiles"], tiles_cover(px))
                    if px:
                        worst["w"] = max(worst["w"], max(xs) - min(xs) + 1)
                        worst["h"] = max(worst["h"], max(ys) - min(ys) + 1)
                    if ask and not crouch:
                        picture(px, M.palette(rom, wid), os.path.join(
                            OUT, "%d-%s-t%02d.png" % (wid, "left" if left else "right", s)))
        print("%2d %-16s parts %d  bands with a pixel %d of %d  extent %d x %d px  tiles %d (lane W holds 32)" % (
            wid, M.name(rom, wid), worst["parts"], worst["bands"], 2 * worst["parts"], worst["w"], worst["h"],
            worst["tiles"]))


if __name__ == "__main__":
    main()
