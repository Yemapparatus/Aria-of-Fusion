"""What pictures of Samus the Fusion half already holds, rendered without an emulator.

The lead asked for her own forward-facing picture on Aria's pause page instead of our drawing. The art is in the
Fusion ROM; this script reads it (never committing a byte of it), decompresses what is compressed and writes PNGs
under build/samus-menu/art/ so the look can be judged before any of it is wired into the image.

  python3 tools/spikes/samus-menu/fusion_art.py            every candidate
  python3 tools/spikes/samus-menu/fusion_art.py status     one of them

Addresses are vanilla Fusion (USA) bus addresses, read from the decompilation's own data index
(ref/mf/database.json); nothing is copied from it.
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "samus-menu", "art")

# vanilla Fusion (USA) addresses
PAUSE_BG_PAL = 0x08565808      # 13 rows
PAUSE_OBJ_PAL = 0x08565B48     # 16 rows
NAV_SAMUS_PAL = 0x08565D48     # 3 rows
PAUSE_BG_GFX = 0x0856A254      # lz
PAUSE_OBJ_GFX = 0x0856F71C     # lz
STATUS_TILEMAP = 0x085748AC    # lz
END_NOHELM_PAL = 0x08749800    # 10 rows
END_SUITLESS_PAL = 0x08749940  # 10 rows
END_OBJ_PAL = 0x08749A80       # 16 rows
END_SUITED = [0x08753FF8, 0x08754D4C, 0x08755720, 0x08756470, 0x085771C0,
              0x08757F00, 0x08758DB4, 0x08759C00, 0x0875A828, 0x0875B694]
END_NOHELM = [0x0875BE54, 0x0875CC58]
END_SUITLESS = [0x0875CE48, 0x0875D960]
END_OBJ_GFX = 0x0875ED6C


def rom():
    with open(projconfig.require(projconfig.load(), "FUSION_ROM"), "rb") as f:
        return f.read()


def lz77(data, addr):
    """BIOS LZ77 (the GBA's own format, SWI 0x11/0x12). Returns the bytes and how many were read."""
    p = addr & 0x01FFFFFF
    if data[p] != 0x10:
        raise ValueError("0x%08X is not LZ77 (first byte 0x%02X)" % (addr, data[p]))
    size = data[p + 1] | data[p + 2] << 8 | data[p + 3] << 16
    out = bytearray()
    p += 4
    while len(out) < size:
        flags = data[p]
        p += 1
        for b in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> b):
                a, c = data[p], data[p + 1]
                p += 2
                n, disp = (a >> 4) + 3, ((a & 0x0F) << 8 | c) + 1
                for _ in range(n):
                    out.append(out[len(out) - disp])
            else:
                out.append(data[p])
                p += 1
    return bytes(out), p - (addr & 0x01FFFFFF)


def pal(data, addr, rows):
    p = addr & 0x01FFFFFF
    return [[struct.unpack_from("<H", data, p + r * 32 + i * 2)[0] for i in range(16)] for r in range(rows)]


def rgb(c):
    return ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)


def png(path, pix, w, h, scale=1):
    """pix: a list of h rows of w (r, g, b) triples."""
    raw = b""
    for row in pix:
        line = b"".join(bytes(p) * scale for p in row)
        raw += (b"\x00" + line) * scale

    def chunk(tag, d):
        return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d) & 0xFFFFFFFF)
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 2, 0, 0, 0))
    out += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(out)


def tile_px(gfx, t, x, y):
    """The 4bpp index of one pixel of tile t."""
    byte = gfx[t * 32 + y * 4 + x // 2]
    return (byte & 0x0F) if (x & 1) == 0 else (byte >> 4)


def sheet(path, gfx, palette, cols=32, scale=3, back=(255, 0, 255)):
    """Every tile of a 4bpp block, side by side, drawn with one palette row."""
    n = len(gfx) // 32
    rows_ = (n + cols - 1) // cols
    w, h = cols * 8, rows_ * 8
    pix = [[back] * w for _ in range(h)]
    for t in range(n):
        tx, ty = (t % cols) * 8, (t // cols) * 8
        for y in range(8):
            for x in range(8):
                i = tile_px(gfx, t, x, y)
                pix[ty + y][tx + x] = back if i == 0 else rgb(palette[i])
    png(path, pix, w, h, scale)
    return n


def tilemap(path, gfx, tm, palettes, w=32, h=32, scale=3, back=(255, 0, 255)):
    """A BG tilemap drawn with the palette row each cell names."""
    pix = [[back] * (w * 8) for _ in range(h * 8)]
    for cy in range(h):
        for cx in range(w):
            i = (cy * w + cx) * 2
            if i + 1 >= len(tm):
                continue
            cell = tm[i] | tm[i + 1] << 8
            t, hf, vf, pl = cell & 0x3FF, cell >> 10 & 1, cell >> 11 & 1, cell >> 12
            if (t + 1) * 32 > len(gfx):
                continue
            for y in range(8):
                for x in range(8):
                    v = tile_px(gfx, t, 7 - x if hf else x, 7 - y if vf else y)
                    pix[cy * 8 + y][cx * 8 + x] = back if v == 0 else rgb(palettes[pl % len(palettes)][v])
    png(path, pix, w * 8, h * 8, scale)


def crop(path, gfx, tiles, cols, palette, scale=7, back=(255, 0, 255)):
    """A rectangle of chosen tiles, for looking at one picture closely."""
    rows_ = len(tiles) // cols
    pix = [[back] * (cols * 8) for _ in range(rows_ * 8)]
    for k, t in enumerate(tiles):
        tx, ty = (k % cols) * 8, (k // cols) * 8
        for y in range(8):
            for x in range(8):
                i = tile_px(gfx, t, x, y)
                pix[ty + y][tx + x] = back if i == 0 else rgb(palette[i])
    png(path, pix, cols * 8, rows_ * 8, scale)


def main():
    which = sys.argv[1:] or ["status", "obj", "ending"]
    data = rom()
    os.makedirs(OUT, exist_ok=True)
    if "status" in which:
        gfx, used = lz77(data, PAUSE_BG_GFX)
        tm, _ = lz77(data, STATUS_TILEMAP)
        ps = pal(data, PAUSE_BG_PAL, 13)
        print("pause bg gfx: %d bytes (%d tiles), read %d; status tilemap %d bytes"
              % (len(gfx), len(gfx) // 32, used, len(tm)))
        sheet(os.path.join(OUT, "pause-bg-sheet.png"), gfx, ps[0])
        tilemap(os.path.join(OUT, "status-screen.png"), gfx, tm, ps)
    if "obj" in which:
        gfx, used = lz77(data, PAUSE_OBJ_GFX)
        ps = pal(data, PAUSE_OBJ_PAL, 16)
        ns = pal(data, NAV_SAMUS_PAL, 3)
        print("pause obj gfx: %d bytes (%d tiles), read %d" % (len(gfx), len(gfx) // 32, used))
        for r in (0, 1, 2):
            sheet(os.path.join(OUT, "pause-obj-sheet-nav%d.png" % r), gfx, ns[r], cols=32, scale=2)
        sheet(os.path.join(OUT, "pause-obj-sheet-obj0.png"), gfx, ps[0], cols=32, scale=2)
    if "ending" in which:
        pn, pu, po = pal(data, END_NOHELM_PAL, 10), pal(data, END_SUITLESS_PAL, 10), pal(data, END_OBJ_PAL, 16)
        for name, addrs, ps in (("nohelm", END_NOHELM, pn), ("suitless", END_SUITLESS, pu),
                                ("suited", END_SUITED[:2], po), ("endobj", [END_OBJ_GFX], po)):
            for k, a in enumerate(addrs):
                gfx, _ = lz77(data, a)
                print("ending %s[%d] 0x%08X: %d bytes (%d tiles)" % (name, k, a, len(gfx), len(gfx) // 32))
                sheet(os.path.join(OUT, "ending-%s-%d.png" % (name, k)), gfx, ps[0], cols=32, scale=2)
    print("pictures in", OUT)


if __name__ == "__main__":
    main()
