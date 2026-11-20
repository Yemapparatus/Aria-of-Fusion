#!/usr/bin/env python3
"""Lane B, round 5 (docs/design/m8-soma-bosses.md 11): the HUD labels' masks for src/soma/hud.c LBL_OUT / LBL_FILL.

His labels "HP" and "MP" are glyphs drawn for this project (hud.c; 5 x 7 px, one bit a pixel, top row first). Until
round 5 hud.c drew them every frame with put_glyph (an 8 x 8 pixel array: a one-pixel outline around the glyph, then
the glyph's fill), which cost 34.5 scanlines a frame. This works out put_glyph's output once, per tile and row, as two
masks (a nibble 0xF for each outline pixel, and for each fill pixel); hud.c colours them with the sampled indices.
Prints the C tables. No game data is read.

    python3 tools/spikes/soma-bosses/hud_labels.py
"""
GLYPHS = {"H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11], "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
          "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11]}
TILES = (("H", 1), ("P", 0), ("M", 1), ("P", 0))     # tiles 0x50, 0x51, 0x58, 0x59 and their glyphs' first column


def put_glyph(g, x0, o=1, f=2):
    """hud.c put_glyph, as written: the outline first (into empty pixels only; columns or rows off the tile skipped,
    as the unsigned compare skips them), then the fill over it."""
    px = [[0] * 8 for _ in range(8)]
    for y in range(1, 8):
        for x in range(5):
            if g[y - 1] & (0x10 >> x):
                for dy in range(3):
                    for dx in range(3):
                        yy, xx = y + dy - 1, x0 + x + dx - 1
                        if 0 <= yy < 8 and 0 <= xx < 8 and not px[yy][xx]:
                            px[yy][xx] = o
    for y in range(1, 8):
        for x in range(5):
            if g[y - 1] & (0x10 >> x) and x0 + x < 8:
                px[y][x0 + x] = f
    return px


def masks(px, o=1, f=2):
    out, fill = [], []
    for row in px:
        out.append(sum(0xF << (4 * x) for x in range(8) if row[x] == o))
        fill.append(sum(0xF << (4 * x) for x in range(8) if row[x] == f))
    return out, fill


def main():
    rows = [masks(put_glyph(GLYPHS[n], x0)) for n, x0 in TILES]
    for k, name in ((0, "LBL_OUT"), (1, "LBL_FILL")):
        print("static const u32 %s[4][8] = {" % name)
        for (n, _), r in zip(TILES, rows):
            print("    { %s },   /* %s */" % (", ".join("0x%08X" % v for v in r[k]), n))
        print("};")


if __name__ == "__main__":
    main()
