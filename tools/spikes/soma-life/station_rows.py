#!/usr/bin/env python3
"""His 64 x 64 cell in Fusion's OBJ VRAM against the page data, tile by tile (docs/design/m4-soma-life.md 2.1).

    python3 tools/spikes/soma-life/station_rows.py [BASE]

Standing in the save room: for each of the 8 rows of 8 tiles, which tiles differ from Aria's page for the frame the
unit says is drawn, and which tiles of the page are not blank. Also an enlarged crop of him.
"""
import os
import sys

import sl
from aria_rows import combined, PAGES_VANILLA

BASE = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "vanilla" else None


def frame_tile(r):
    return 32 * r if r < 4 else 8 + 32 * (r - 4)


def main():
    img, info = sl.image("life", BASE)
    out = os.path.join(sl.OUT, "station-rows" + ("-" + BASE if BASE else ""))
    s = sl.Session(img, out)
    t = s.t
    pages = combined(PAGES_VANILLA)
    try:
        s.to_fusion(0x0003, 200, 60)
        t.run(60)
        n = t.read(0x03006073, 8)
        pg = bytes(t.mem(pages + (n >> 2) * 0x2004 + 4, 0x2000))
        base = (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
        print("frame", n, "copied", t.read(0x0300607C, 8))
        for r in range(8):
            src = pg[base + r * 0x200: base + r * 0x200 + 0x100]
            got = bytes(t.mem(0x06010000 + frame_tile(r) * 32, 0x100))
            diff = [c for c in range(8) if src[c * 32:c * 32 + 32] != got[c * 32:c * 32 + 32]]
            data = [c for c in range(8) if any(src[c * 32:c * 32 + 32])]
            vdat = [c for c in range(8) if any(got[c * 32:c * 32 + 32])]
            print("row", r, "tile 0x%02X" % frame_tile(r), "differs at columns", diff, "page data", data, "vram data", vdat)
        px = t.pixels(os.path.join(out, "stand.png"))
        ents = sl.oam_on_screen(t)
        for e in ents:
            print(e)
        body = [e for e in ents if e[3] == 0][0]
        sl.sheet([sl.crop(px, body[2] - 8, body[1] - 8, 80, 80)], os.path.join(out, "cell.png"), cols=1)
    finally:
        s.close()


if __name__ == "__main__":
    main()
