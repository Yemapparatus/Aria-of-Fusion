#!/usr/bin/env python3
"""The castle's ship (the lead, 2026-11-26: the ship lands in 05-07 and stays as a save and recharge point;
docs/design/m14-ship-garden.md): Fusion's gunship at rest, composed from the user's Fusion ROM (or an image's Fusion
half). Since lane S of batch 16 (m14-ship-garden.md 9) the Aria unit's src/aria/ship.c draws it at full size from
Fusion's own frames and tile blocks; this composition of the same frames is the checks' reference (an independent
drawing of the picture from the same ROM data, never from the image's VRAM): tools/emu_checks/ship_garden.py compares
the screen with it pixel for pixel.

    python3 tools/ship_gfx.py png OUT.png [BASE]     # the full-size ship and its tile grid, for looking at

Numbers only in committed files: the addresses below are where the data lives (VERIFIED on vanilla and the MARS demo
base: the same), read at run time. Nothing of the ROM is printed or written except into build/.
"""
import struct
import sys

# Fusion vanilla addresses (the image's Fusion half keeps them; VERIFIED the same on the MARS demo base).
GFX = 0x082F159C            # the gunship's sprite graphics (SpriteGfxPtrs[0x1A - 0x10]; 0x3000 bytes, 6 rows of 2D)
PAL = 0x082F459C            # its palette (SpritePalettePtrs[0x1A - 0x10]; 6 rows)
FRAME_BODY = 0x082F465C     # GunshipBody_AI's FrameData -> 14 parts, palette 9
FRAME_COCKPIT = 0x082F46B2  # Gunship_Init's FrameData -> 4 parts, palettes 8 and 9
FRAME_BEAM = 0x082F46CC     # GunshipBeam_Init's FrameData -> 1 part, palette 8
TILE0 = 512                 # the frames' tile numbers start at the sprite graphics' first row (2D, 32 a row)
PAL0 = 8                    # and their palette numbers at OBJ palette row 8
LEFT, TOP, W, H = -96, -104, 192, 104   # the body's and cockpit's extent around the sprite's origin
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
         (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def _h(rom, a):
    return struct.unpack_from("<H", rom, a - 0x08000000)[0]


def parts(rom, frame):
    """The frame's parts: (x, y, w, h, hflip, vflip, tile, palette row offset), as Fusion's OAM data holds them."""
    out = []
    for i in range(_h(rom, frame)):
        a0, a1, a2 = (_h(rom, frame + 2 + 6 * i + 2 * k) for k in range(3))
        y = a0 & 0xFF
        y = y - 256 if y >= 128 else y
        x = a1 & 0x1FF
        x = x - 512 if x >= 256 else x
        w, h = SIZES[(a0 >> 14, a1 >> 14)]
        out.append((x, y, w, h, bool(a1 & 0x1000), bool(a1 & 0x2000), a2 & 0x3FF, (a2 >> 12) - PAL0))
    return out


def pixel(rom, p, sx, sy):
    """(palette row, colour index) of part p at source point (sx, sy) around the origin, or None (outside or 0)."""
    x, y, w, h, hf, vf, tile, row = p
    px, py = sx - x, sy - y
    if not (0 <= px < w and 0 <= py < h):
        return None
    if hf:
        px = w - 1 - px
    if vf:
        py = h - 1 - py
    t = tile - TILE0 + (py >> 3) * 32 + (px >> 3)
    b = rom[GFX - 0x08000000 + t * 32 + (py & 7) * 4 + ((px & 7) >> 1)]
    c = (b >> 4) if px & 1 else (b & 15)
    return (row, c) if c else None


def compose(rom, scale=2):
    """The ship at rest (body, then the cockpit over it), sampled every `scale` source pixels from the top left of
    its extent: rows of (palette row, index) or None. Fusion draws a frame's first part on top, so each point takes
    the first part that covers it, the cockpit's before the body's."""
    ps = parts(rom, FRAME_COCKPIT) + parts(rom, FRAME_BODY)
    out = []
    for oy in range(H // scale):
        row = []
        for ox in range(W // scale):
            sx, sy = LEFT + ox * scale, TOP + oy * scale
            v = None
            for p in ps:
                v = pixel(rom, p, sx, sy)
                if v:
                    break
            row.append(v)
        out.append(row)
    return out


def palette(rom, row):
    return [_h(rom, PAL + 32 * row + 2 * i) for i in range(16)]


def rgb(c):
    return ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)


def png(path, img, pals, scale=4):
    import zlib
    h, w = len(img), len(img[0])
    raw = b""
    for y in range(h * scale):
        line = b"\x00"
        for x in range(w * scale):
            v = img[y // scale][x // scale]
            grid = (x % (8 * scale) == 0) or (y % (8 * scale) == 0)
            line += bytes((40, 40, 40) if grid and v is None else rgb(pals[v[0]][v[1]]) if v else (16, 16, 24))
        raw += line

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def main(argv):
    if len(argv) < 2 or argv[0] != "png":
        raise SystemExit(__doc__)
    import verify_roms
    rom = verify_roms.verified_rom("fusion")
    if len(argv) > 2 and argv[2] != "vanilla":
        import fusion_base
        rom = fusion_base.rom(argv[2])
    img = compose(rom, scale=1)
    used = sorted({v for r in img for v in r if v})
    print("full size %dx%d, colours used %d: %s" % (len(img[0]), len(img), len(used), used))
    png(argv[1], img, [palette(rom, 0), palette(rom, 1)])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
