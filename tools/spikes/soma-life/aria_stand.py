#!/usr/bin/env python3
"""Soma standing in the castle (Aria's own drawing): his OAM entries and an enlarged crop of his 64 x 64 cell, to
compare with the station's drawing of the same frame.

    python3 tools/spikes/soma-life/aria_stand.py
"""
import os

import sl


def main():
    img, info = sl.image("life")
    out = os.path.join(sl.OUT, "aria-stand")
    s = sl.Session(img, out)
    t = s.t
    try:
        s.new_soma()
        s.play((("LEFT", 50), ("none", 90)))
        px = t.pixels(os.path.join(out, "stand.png"))
        ents = sl.oam_on_screen(t)
        for e in ents:
            print(e)
        body = [e for e in ents if e[3] == 0x390][0]
        sl.sheet([sl.crop(px, body[2] - 8, body[1] - 8, 80, 80)], os.path.join(out, "cell.png"), cols=1)
        print("vram rows", [bytes(t.mem(0x06017200 + r * 0x400 + 0x100 * p, 0x100)).count(0) for p in (0, 1) for r in range(4)])
        # the cell's own pixels in VRAM, lower-right corner tiles (columns 6-7 of rows 6-7)
        for r in (2, 3):
            m = bytes(t.mem(0x06017300 + r * 0x400 + 6 * 32, 64))
            print("lower part row", r, "tiles 6-7 non-zero bytes", sum(1 for b in m if b))
    finally:
        s.close()


if __name__ == "__main__":
    main()
