#!/usr/bin/env python3
"""soma-menu spike (research only): decodes the dumps of aria_menu_probe.py (build/soma-menu/probe/<step>/) into one
picture per layer and a text map, for the survey's layout section (build/soma-menu/aria-menu-survey.md).

    python3 tools/spikes/soma-menu/decode_layers.py [STEP ...]     # default: every step folder of the probe

Writes build/soma-menu/layers/<step>/: bg0.png, bg1.png, obj.png (each alone on black, 240 x 160, scroll and
BGxCNT as dumped), maps.txt (per BG cell: tile index and palette row, for BG0 and BG1; and every visible OAM entry).
Reads only the probe's dumps (git-ignored); writes nothing into the repository. Mode 0, 4bpp layers only (what the
menu uses: measured DISPCNT 0x1300).
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "soma-menu"))
PROBE = os.path.join(BUILD, "probe")
OUT = os.path.join(BUILD, "layers")
W, H = 240, 160
OBJ_SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
             (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def png(path, w, h, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)  # noqa
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def colour(pal, i):
    c = struct.unpack_from("<H", pal, 2 * i)[0]
    return ((c & 31) * 255 // 31, ((c >> 5) & 31) * 255 // 31, ((c >> 10) & 31) * 255 // 31)


def tile_px(vram, base, tile, x, y):
    b = vram[base + tile * 32 + y * 4 + x // 2]
    return (b >> 4) if x & 1 else (b & 15)


def bg(vram, pal, cnt, hofs, vofs):
    cb, sb = ((cnt >> 2) & 3) * 0x4000, ((cnt >> 8) & 31) * 0x800
    img, cells = [None] * (W * H), {}
    for y in range(H):
        for x in range(W):
            mx, my = (x + hofs) & 255, (y + vofs) & 255
            e = struct.unpack_from("<H", vram, sb + ((my >> 3) * 32 + (mx >> 3)) * 2)[0]
            t, hf, vf, p = e & 0x3FF, e >> 10 & 1, e >> 11 & 1, e >> 12
            cells[(mx >> 3, my >> 3)] = (t, p, hf, vf)
            px, py = mx & 7, my & 7
            if hf:
                px = 7 - px
            if vf:
                py = 7 - py
            if cb + t * 32 >= 0x10000:
                continue
            c = tile_px(vram, cb, t, px, py)
            if c:
                img[y * W + x] = colour(pal, p * 16 + c)
    return img, cells


def objs(vram, pal, oam, mapping_1d):
    img, rows = [None] * (W * H), []
    for i in range(127, -1, -1):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
        if (a0 >> 8) & 3 == 2:          # hidden
            continue
        affine = (a0 >> 8) & 1
        w, h = OBJ_SIZES.get((a0 >> 14, a1 >> 14), (8, 8))
        y, x = a0 & 255, a1 & 511
        if y >= 160:
            y -= 256
        if x >= 256:
            x -= 512
        t, p, pri = a2 & 1023, a2 >> 12, (a2 >> 10) & 3
        hf, vf = (a1 >> 12 & 1) and not affine, (a1 >> 13 & 1) and not affine
        rows.append((i, x, y, w, h, t, p, pri, hf, vf, affine, (a0 >> 13) & 1))
        for oy in range(h):
            for ox in range(w):
                sx, sy = x + ox, y + oy
                if not (0 <= sx < W and 0 <= sy < H):
                    continue
                tx, ty = (w - 1 - ox) if hf else ox, (h - 1 - oy) if vf else oy
                if mapping_1d:
                    tn = t + (ty >> 3) * (w >> 3) + (tx >> 3)
                else:
                    tn = t + (ty >> 3) * 32 + (tx >> 3)
                c = tile_px(vram, 0x10000, tn & 1023, tx & 7, ty & 7)
                if c:
                    img[sy * W + sx] = colour(pal, 256 + p * 16 + c)
    return img, sorted(rows)


def flat(img):
    out = bytearray()
    for c in img:
        out += bytes(c or (0, 0, 0))
    return out


def decode(step):
    d = os.path.join(PROBE, step)
    vram = open(os.path.join(d, "vram.bin"), "rb").read()
    pal = open(os.path.join(d, "pal.bin"), "rb").read()
    oam = open(os.path.join(d, "oam.bin"), "rb").read()
    io = open(os.path.join(d, "io.bin"), "rb").read()
    disp = open(os.path.join(d, "disp.bin"), "rb").read()
    dispcnt = struct.unpack_from("<H", io, 0)[0]
    o = os.path.join(OUT, step)
    os.makedirs(o, exist_ok=True)
    lines = ["DISPCNT %04X" % dispcnt]
    for n in (0, 1):
        cnt = struct.unpack_from("<H", io, 8 + 2 * n)[0]
        hofs, vofs = struct.unpack_from("<HH", disp, 8 + 4 * n)
        img, cells = bg(vram, pal, cnt, hofs, vofs)
        png(os.path.join(o, "bg%d.png" % n), W, H, flat(img))
        lines.append("BG%d CNT %04X ofs %d,%d  (cell: tile.palette, '.' = tile 0 or BG0 blank 0x30D)" % (n, cnt, hofs, vofs))
        for cy in range(20):
            row = []
            for cx in range(30):
                t, p, hf, vf = cells[(cx, cy)]
                row.append("   .  " if (t == 0 or (n == 0 and t == 0x30D)) else "%3X.%X%s" % (t, p, "h" if hf else ("v" if vf else " ")))
            lines.append("%2d %s" % (cy, "".join(row)))
    img, rows = objs(vram, pal, oam, dispcnt & 0x40)
    png(os.path.join(o, "obj.png"), W, H, flat(img))
    lines.append("OAM (slot, x, y, w, h, tile, palette, priority, hflip, vflip, affine, 8bpp)")
    lines += ["  %r" % (r,) for r in rows if -64 < r[1] < 240 and -64 < r[2] < 160]
    with open(os.path.join(o, "maps.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return o


def main():
    steps = sys.argv[1:] or sorted(s for s in os.listdir(PROBE) if os.path.isdir(os.path.join(PROBE, s)))
    for s in steps:
        print(decode(s))


if __name__ == "__main__":
    main()
