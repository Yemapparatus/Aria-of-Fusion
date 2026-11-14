"""One frame of Samus as Fusion itself draws her, read from the Fusion ROM.

Her graphics are not compressed. A frame of Fusion's animation data (mf struct SamusAnimData: top graphics, bottom
graphics, OAM frame, timer) points at two blobs, each beginning with two counts in tiles -- the upper band and the
lower band of that half of her -- followed by 8x8 4bpp tiles. Fusion sends them to OBJ VRAM at fixed tiles (mf
TransferSamusGraphics): body upper band at 0, legs upper band at 20, body lower band at 32, legs lower band at 52,
in a sheet 32 tiles wide. The frame's OAM says where each piece of her goes.

This module composes a frame into a picture of palette indices, which is what the pause page's portrait draws
(src/samus/life.c sm_life_portrait, docs/design/m4-samus-life.md 5) and what the samus-life check compares the
drawn tiles with. No byte of either game is kept here: everything is read from the ROM at run time.

Addresses are vanilla Fusion (USA) bus addresses. They hold byte for byte on all three Fusion bases (vanilla, mars
and mars-demo; checked with tools/patchspec.py guard on 2026-11-13).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402

# mf sSamusAnim_OnSavePad_Right, the pose Fusion stands her in facing the screen; its frame 1 is her plain standing
# frame, and Fusion's elevator animation points at the same three blobs.
FRONT_ANIM = 0x082CB6B8
FRONT_FRAME = 1
ANIM_ENTRY = 16                          # sizeof(struct SamusAnimData)
SAMUS_PAL = 0x0828DD7C                   # mf sSamusPal_Default_Row0_Fusion: her colours at the start of the game

# [shape][size] -> (tiles across, tiles down), the GBA's own OBJ sizes
OBJ_SIZE = (((1, 1), (2, 2), (4, 4), (8, 8)),
            ((2, 1), (4, 1), (4, 2), (8, 4)),
            ((1, 2), (1, 4), (2, 4), (4, 8)))


def load_rom(path=None):
    return open(path or projconfig.require(projconfig.load(), "FUSION_ROM"), "rb").read()


def _off(addr):
    return addr & 0x01FFFFFF


def _u16(rom, addr):
    return struct.unpack_from("<H", rom, _off(addr))[0]


def _u32(rom, addr):
    return struct.unpack_from("<I", rom, _off(addr))[0]


def frame(rom, anim=FRONT_ANIM, index=FRONT_FRAME):
    """(top graphics, bottom graphics, OAM frame) of one frame of an animation."""
    a = anim + index * ANIM_ENTRY
    return _u32(rom, a), _u32(rom, a + 4), _u32(rom, a + 8)


def parts(rom, oam):
    """The OAM frame as a list of pieces: a count, then three attributes each."""
    out = []
    for k in range(_u16(rom, oam)):
        a0, a1, a2 = (_u16(rom, oam + 2 + k * 6), _u16(rom, oam + 4 + k * 6), _u16(rom, oam + 6 + k * 6))
        y = (a0 & 0xFF) - (256 if (a0 & 0x80) else 0)
        x = (a1 & 0x1FF) - (512 if (a1 & 0x100) else 0)
        w, h = OBJ_SIZE[a0 >> 14][a1 >> 14]
        out.append({"x": x, "y": y, "w": w, "h": h, "tile": a2 & 0x3FF, "pal": a2 >> 12,
                    "hflip": (a1 >> 12) & 1, "vflip": (a1 >> 13) & 1})
    return out


def sheet(rom, top, bottom):
    """Her OBJ VRAM as Fusion fills it for this frame: {sheet tile: 32 bytes}."""
    out = {}
    for blob, upper, lower in ((top, 0, 32), (bottom, 20, 52)):
        p = _off(blob)
        n_up, n_low = rom[p], rom[p + 1]
        p += 2
        for i in range(n_up):
            out[upper + i] = rom[p + i * 32:p + i * 32 + 32]
        p += n_up * 32
        for i in range(n_low):
            out[lower + i] = rom[p + i * 32:p + i * 32 + 32]
    return out


def bounds(ps):
    """The pieces' own rectangle, in pixels, relative to her origin."""
    return (min(p["x"] for p in ps), min(p["y"] for p in ps),
            max(p["x"] + p["w"] * 8 for p in ps), max(p["y"] + p["h"] * 8 for p in ps))


def picture(rom, anim=FRONT_ANIM, index=FRONT_FRAME):
    """The frame as rows of palette indices, 0 where nothing of her is drawn."""
    top, bottom, oam = frame(rom, anim, index)
    ps, tiles_ = parts(rom, oam), sheet(rom, top, bottom)
    x0, y0, x1, y1 = bounds(ps)
    w, h = x1 - x0, y1 - y0
    pic = [[0] * w for _ in range(h)]
    for p in ps:
        for ty in range(p["h"]):
            for tx in range(p["w"]):
                src = p["tile"] + (p["h"] - 1 - ty if p["vflip"] else ty) * 32 \
                    + (p["w"] - 1 - tx if p["hflip"] else tx)
                data = tiles_.get(src)
                if data is None:
                    continue
                for yy in range(8):
                    for xx in range(8):
                        sx = 7 - xx if p["hflip"] else xx
                        sy = 7 - yy if p["vflip"] else yy
                        b = data[sy * 4 + sx // 2]
                        v = (b & 0x0F) if (sx & 1) == 0 else (b >> 4)
                        if v:
                            pic[p["y"] + ty * 8 + yy - y0][p["x"] + tx * 8 + xx - x0] = v
    return pic


def box(rom, size=48, back=1, anim=FRONT_ANIM, index=FRONT_FRAME):
    """The frame centred in a square of `size` pixels, everything she does not cover drawn with index `back`."""
    pic = picture(rom, anim, index)
    h, w = len(pic), len(pic[0])
    ox, oy = (size - w) // 2, (size - h) // 2
    out = [[back] * size for _ in range(size)]
    for y in range(h):
        for x in range(w):
            if 0 <= y + oy < size and 0 <= x + ox < size and pic[y][x]:
                out[y + oy][x + ox] = pic[y][x]
    return out


def tiles_of(pic):
    """A square picture as 4bpp tiles, row of cells by row of cells, the order the portrait's cells are in."""
    out = bytearray()
    n = len(pic) // 8
    for cy in range(n):
        for cx in range(n):
            for r in range(8):
                row = pic[cy * 8 + r]
                for b in range(4):
                    out.append((row[cx * 8 + b * 2] & 0x0F) | ((row[cx * 8 + b * 2 + 1] & 0x0F) << 4))
    return bytes(out)


def palette(rom, addr=SAMUS_PAL):
    return [_u16(rom, addr + i * 2) for i in range(16)]


def main():
    rom = load_rom()
    top, bottom, oam = frame(rom)
    ps = parts(rom, oam)
    print("frame: top 0x%08X bottom 0x%08X oam 0x%08X, %d pieces, bounds %r"
          % (top, bottom, oam, len(ps), bounds(ps)))
    for p in ps:
        print("  ", p)
    pic = picture(rom)
    used = sorted({v for row in pic for v in row if v})
    print("picture %dx%d, indices used %r" % (len(pic[0]), len(pic), used))
    ramp = " .:-=+*#%@$&XW"
    for row in box(rom, back=0):
        print("".join(" " if not v else ramp[v % len(ramp)] for v in row))


if __name__ == "__main__":
    main()
