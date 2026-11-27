#!/usr/bin/env python3
"""Lane P evidence for the castle palette (batch 8; docs/design/m14-patcher.md 13): seed 1 built with Aria's own
palette and with Symphony of the Colors, each booted from New as Soma (the tracer, the kernel's screen) to the
castle's 00-00; a screenshot of each and the pixels that differ.

    python3 tools/spikes/patcher/palette_look.py         -> build/patcher/palette-look/{aria,symphony}-00-00.png

Also prints how the two images differ: only inside Aria's region, at the recolour's colours (moved by ARIA_DELTA),
besides the seed's code (the seed region's header and MARS's seed hash: the code carries the setting).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.adventure_play import Session  # noqa: E402
from rando.gen import core, data  # noqa: E402

OUT = os.path.join(ROOT, "build", "patcher", "palette-look")


def main():
    C.set_out(OUT)
    d = data.load_dir()
    P, res, imgs = [], {}, {}
    for value in ("aria", "symphony"):
        spec = json.loads(core.generate({"castle_palette": value}, 1, d).spec_json())
        out = os.path.join(OUT, value)
        info = build_combined.rando_build(out, seedspec=spec)
        img = os.path.join(out, "combined.gba")
        with open(img, "rb") as f:
            imgs[value] = f.read()
        s = Session(OUT, value, img, info, b"\xff" * T.SRAM_SIZE, P)
        p = s.open()
        t = p.t
        try:
            H.new_game(p, 1, P, "New as Soma, %s" % value)
            p.run(90)
            t.shot(os.path.join(OUT, "%s-00-00.png" % value))
            res[value] = {"room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)], "pixels": t.pixels()[2]}
        finally:
            s.close()
    a, b = imgs["aria"], imgs["symphony"]
    diff = [i for i in range(len(a)) if a[i] != b[i]]
    aria_lo, aria_hi = 0x00800000, 0x01000000
    inside = [i for i in diff if aria_lo <= i < aria_hi]
    px = sum(1 for x, y in zip(res["aria"]["pixels"], res["symphony"]["pixels"]) if x != y)
    print("rooms: aria %r, symphony %r; screen bytes differing: %d of %d; image bytes differing: %d, %d of them in "
          "Aria's region (0x%08X-0x%08X), the rest at %s" % (
              res["aria"]["room"], res["symphony"]["room"], px, len(res["aria"]["pixels"]), len(diff), len(inside),
              0x08000000 + min(inside), 0x08000000 + max(inside) + 1,
              sorted({"0x%08X" % (0x08000000 + (i & ~0xFFF)) for i in diff if not aria_lo <= i < aria_hi})[:8]))
    if P:
        print("problems: %s" % P[:4])
    return 0


if __name__ == "__main__":
    sys.exit(main())
