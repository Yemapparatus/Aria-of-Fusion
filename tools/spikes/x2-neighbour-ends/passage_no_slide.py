#!/usr/bin/env python3
"""Spike (lane X2): Soma arriving in a one-block passage in the playtest mode's image (the visitor's grant is the
back-dash only, numbers.h SOMA_MODE_ABILITIES: his slide is Skeleton Blaze from his record), without the soul. Does he
get out? Cold-boot arrival as Soma at the passage end (his record as a fresh New leaves it: no ability soul), then
DOWN+A toward the door and away from it, plain walking, jumping; his move byte and Fusion's x after each.

    python3 tools/spikes/x2-neighbour-ends/passage_no_slide.py [END]     # default fusion/md-s6-passage-s6
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import x_crossings as X  # noqa: E402
import sram_trace as T  # noqa: E402


def main(argv):
    end = argv[0] if argv else "fusion/md-s6-passage-s6"
    hero = argv[1] if len(argv) > 1 else "soma"
    out = os.path.join(projconfig.BUILD, "x2-probe")
    C.set_out(out)
    links = X.write_links(os.path.join(out, "links-none.json"), [])
    img, _ = C.build_variant("x2-noslide-" + hero, units="all", hero_units=True, samus_mode=True,
                             cold_boot_arrival=end.replace("/", ":", 1), cold_boot_hero=hero, links=links,
                             **C.base_opts("mars-demo"))
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    try:
        t.until(400, X.F_SUB1, 16, "==", X.F_PLAYING)
        t.run(20)
        res = {"start": (t.read(X.F_X, 16), t.read(X.F_Y, 16), t.read(X.SOMA_MOVE, 8), t.read(0x03006022, 8))}
        for name, keys in (("slide-right", "DOWN+A+RIGHT"), ("slide-left", "DOWN+A+LEFT"), ("walk-right", "RIGHT"),
                           ("walk-left", "LEFT"), ("jump", "A"), ("down-right", "DOWN+RIGHT"), ("down-left", "DOWN+LEFT")):
            for _ in range(4):
                t.keys(keys)
                t.run(3)
                t.keys("none")
                t.run(12)
            res[name] = (t.read(X.F_X, 16), t.read(X.F_Y, 16), t.read(X.SOMA_MOVE, 8), t.read(X.F_XING) != 0,
                         t.read(X.F_ROOM, 8))
        t.shot(os.path.join(out, "noslide.png"))
        for k, v in res.items():
            print(k, v)
    finally:
        t.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
