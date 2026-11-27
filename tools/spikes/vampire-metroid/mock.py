#!/usr/bin/env python3
"""Lane V's spike (R2 batch 16; docs/design/m14-vampire-metroid.md 5): a mock of the vampire Metroid in its exact
colours (tools/samus_pickups.py VAMPIRE_COLOURS over the Metroid's own palette), composited over the check's picture,
beside the colours the castle draws today (each index mapped to the nearest of Samus's OBJ row 2). No game change.

    python3 tools/spikes/vampire-metroid/mock.py [PICTURE]   # default build/test/vampire-metroid/V-beside.png

The vampire Metroid's drawn 16 x 16 frame is found in the picture: each of the picture's four frames, drawn through
the castle's map (the build's own her_row_maps, colours read from the ROM), is matched at every place near the
check's recorded spot; the best match (every opaque pixel within 8 of each channel) is redrawn there in the exact
colours. Outputs under build/vampire-metroid/:
    mock-exact.png         the whole picture with the vampire Metroid in its exact colours
    mock-compare-zoom.png  4 x: the check's strip (V-beside-zoom.png's) as drawn today, then the same in exact colours
Colours are 5-bit GBA values shown as 8-bit by c * 255 // 31 here; the emulator's own conversion may differ by a few
units, which the match allows.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

import fusion_base  # noqa: E402
import samus_pickups as SP  # noqa: E402
import title_art  # noqa: E402
from emu_checks.foreign_r2 import _png_rgb  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "vampire-metroid")
VAMPIRE, GRAPHIC = 30, 30


def pal(rom, a):
    return [struct.unpack_from("<H", rom, a - 0x08000000 + 2 * i)[0] for i in range(16)]


def rgb8(c):
    return tuple(((c >> s) & 31) * 255 // 31 for s in (0, 5, 10))


def frames(rom, tiles):
    """The picture's four frames as 16 x 16 colour indices (pickups.c pk_tiles' layout)."""
    g = rom[tiles - 0x08000000 + 512 * GRAPHIC:tiles - 0x08000000 + 512 * (GRAPHIC + 1)]
    out = []
    for f in range(4):
        px = [[0] * 16 for _ in range(16)]
        for t in range(4):
            for y in range(8):
                for x in range(8):
                    b = g[f * 128 + t * 32 + y * 4 + x // 2]
                    px[(t // 2) * 8 + y][(t % 2) * 8 + x] = (b >> 4) if x & 1 else (b & 15)
        out.append(px)
    return out


def main(picture):
    rom = fusion_base.rom("mars")
    tiles = SP.find_tank_tiles(rom)
    maps = SP.her_row_maps(rom, tiles, True)
    m = maps[VAMPIRE]
    row = pal(rom, dict(SP.HER_ROWS)[m["row"]])
    drawn = [rgb8(row[m["lut"][i]]) for i in range(16)]                 # as the castle draws it today
    exact = [rgb8(c) for c in SP.vampire_palette(pal(rom, SP.ALT_TANK_PAL))]   # VAMPIRE_COLOURS over palette 1
    res = json.load(open(os.path.join(os.path.dirname(picture), "result.json")))["V"]
    vx, vy = res["vampire_at"]
    w, rows = _png_rgb(picture)
    best = None
    for fi, px in enumerate(frames(rom, tiles)):
        for oy in range(vy - 32, vy + 8):
            for ox in range(vx - 24, vx + 8):
                if not (0 <= ox and ox + 16 <= w and 0 <= oy and oy + 16 <= len(rows)):
                    continue
                n = bad = 0
                for y in range(16):
                    for x in range(16):
                        i = px[y][x]
                        if i:
                            n += 1
                            if max(abs(a - b) for a, b in zip(rows[oy + y][ox + x], drawn[i])) > 8:
                                bad += 1
                if best is None or bad < best[0]:
                    best = (bad, n, fi, ox, oy)
    bad, n, fi, ox, oy = best
    print("match: frame %d at (%d, %d), %d of %d opaque pixels off" % (fi, ox, oy, bad, n))
    px = frames(rom, tiles)[fi]
    mock = [list(r) for r in rows]
    for y in range(16):
        for x in range(16):
            if px[y][x]:
                mock[oy + y][ox + x] = exact[px[y][x]]
    title_art.write_png(os.path.join(OUT, "mock-exact.png"), mock, zoom=1)
    mx = res.get("metroid_at", [vx + 40, vy])[0]
    x0, x1 = max(0, min(vx, mx) - 24), min(w, max(vx, mx) + 24)
    y0, y1 = max(0, vy - 28), min(len(rows), vy + 12)
    strip = [list(r[x0:x1]) + [(0, 0, 0)] * 4 + list(mr[x0:x1]) for r, mr in zip(rows[y0:y1], mock[y0:y1])]
    title_art.write_png(os.path.join(OUT, "mock-compare-zoom.png"), strip, zoom=4)
    print("drawn today:", {i: drawn[i] for i in (7, 8, 9, 12, 13, 14, 15)})
    print("exact:      ", {i: exact[i] for i in (7, 8, 9, 12, 13, 14, 15)})
    # an alternative for the lead (not built): the dome itself pale (8 is the dome's fill, 9 its rim: the drawn frames
    # show 8 covering most of it), the rim white, the inside dark crimson; mapped to row 2 as the castle would, and exact
    p1 = pal(rom, SP.ALT_TANK_PAL)
    alt = [(ALT[i][0] | ALT[i][1] << 5 | ALT[i][2] << 10) if i in ALT else p1[i] for i in range(16)]
    lut = [0] + [min(range(1, 16), key=lambda j: SP.colour_error(alt[i], row[j])) for i in range(1, 16)]
    alt_drawn, alt_exact = [rgb8(row[lut[i]]) for i in range(16)], [rgb8(c) for c in alt]
    panels = [rows]
    for colours in (alt_drawn, alt_exact):
        pic = [list(r) for r in rows]
        for y in range(16):
            for x in range(16):
                if px[y][x]:
                    pic[oy + y][ox + x] = colours[px[y][x]]
        panels.append(pic)
    strip = [sum((list(p[y][x0:x1]) + [(0, 0, 0)] * 4 for p in panels), []) for y in range(y0, y1)]
    title_art.write_png(os.path.join(OUT, "mock-alt-compare-zoom.png"), strip, zoom=4)
    print("alternative, row 2:", {i: alt_drawn[i] for i in sorted(ALT)})


ALT = {9: (31, 31, 31), 8: (24, 25, 26), 7: (14, 0, 4), 14: (16, 0, 0), 15: (31, 4, 4), 12: (14, 14, 16),
       13: (31, 31, 31)}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(projconfig.BUILD, "test", "vampire-metroid",
                                                            "V-beside.png"))
