#!/usr/bin/env python3
"""Which rows of his graphics page Aria itself copies for a frame (docs/design/m4-soma-life.md 2.1).

    python3 tools/spikes/soma-life/aria_rows.py

In the castle, for several moments (standing, walking, a jump, a crouch), reads the eight 0x100-byte rows of Soma's
OBJ block (0x06017200 + part * 0x100 + row * 0x400) and finds each in the page data of the Aria half. Prints, per
moment, the frame number that matches and which of the 8 rows hold the page's bytes and which are blank in VRAM while
the page has data there (rows Aria does not copy, or clears).
"""
import os
import subprocess
import sys

import sl

PAGES_VANILLA = 0x081604A8


def combined(addr):
    out = subprocess.check_output([sys.executable, os.path.join(sl.TOOLS, "layout.py"), "aria", "0x%08X" % addr],
                                  text=True)
    import re
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16)


def main():
    img, info = sl.image("life")
    out = os.path.join(sl.OUT, "aria-rows")
    s = sl.Session(img, out)
    t = s.t
    pages = combined(PAGES_VANILLA)
    try:
        s.new_soma()
        moments = [("stand", (("LEFT", 50), ("none", 90))), ("walk", (("LEFT", 23),)), ("jump", (("A", 12),)),
                   ("fall", (("none", 14),)), ("crouch", (("none", 40), ("DOWN", 30))), ("swing", (("none", 20), ("B", 10)))]
        cache = {}
        for name, seq in moments:
            for k, n in seq:
                t.keys(k)
                t.run(n)
            rows = [bytes(t.mem(0x06017200 + p * 0x100 + r * 0x400, 0x100)) for p in (0, 1) for r in range(4)]
            best = None
            for n in range(148):
                if n >> 2 not in cache:
                    cache[n >> 2] = bytes(t.mem(pages + (n >> 2) * 0x2004 + 4, 0x2000))
                pg = cache[n >> 2]
                base = (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
                src = [pg[base + r * 0x200: base + r * 0x200 + 0x100] for r in range(8)]
                same = [rows[r] == src[r] for r in range(8)]
                score = sum(same)
                if best is None or score > best[0]:
                    best = (score, n, same, [any(x) for x in src], [any(x) for x in rows])
            print(name, "frame", best[1], "rows equal", best[2], "page row has data", best[3], "vram row has data", best[4])
        t.keys("none")
    finally:
        s.close()


if __name__ == "__main__":
    main()
