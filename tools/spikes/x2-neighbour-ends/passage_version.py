#!/usr/bin/env python3
"""Spike (lane X2): which version of the Main Deck - Sector 2 passage room Fusion's own (unlinked) area connection
loads. Rooms 0/55 and 0/68 (and 2/24 and 2/36) are two versions of one place (m2-boundaries-fusion.md 1). Cold boot
as Samus into a passage end with no links, roll out through its door (vanilla), and read the area, room and door
Fusion arrives at.

    python3 tools/spikes/x2-neighbour-ends/passage_version.py [BASE]     # BASE vanilla (default) or mars-demo
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import x_crossings as X  # noqa: E402
import sram_trace as T  # noqa: E402

ENDS = ("fusion/md-s2-passage-s2", "fusion/md-s2-passage-b-s2", "fusion/md-s2-passage-md", "fusion/md-s2-passage-b-md")


def main(argv):
    base = argv[0] if argv else None
    base = None if base == "vanilla" else base
    out = os.path.join(projconfig.BUILD, "x2-probe")
    C.set_out(out)
    links = X.write_links(os.path.join(out, "links-none.json"), [])
    recs = X.records()
    rom = X.fusion_rom(base)
    for end in ENDS:
        rec = recs[end]
        img, _ = C.build_variant("x2-version-%s%s" % (end.split("/")[1], C.base_suffix(base)), units="all",
                                 hero_units=True, cold_boot_arrival=end.replace("/", ":", 1), cold_boot_hero="samus",
                                 links=links, **C.base_opts(base))
        t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
        try:
            t.until(400, X.F_SUB1, 16, "==", X.F_PLAYING)
            t.run(10)
            exp = X.fusion_door_facts(rec, rom)
            t.keys("RIGHT" if exp["inward"] == "LEFT" else "LEFT")
            r0 = (t.read(X.F_AREA, 8), t.read(X.F_ROOM, 8))
            for _ in range(60):
                t.run(5)
                if (t.read(X.F_AREA, 8), t.read(X.F_ROOM, 8)) != r0:
                    break
            t.keys("none")
            t.until(200, X.F_SUB1, 16, "==", X.F_PLAYING)
            print(end, "from", r0, "-> area %d room %d door %d" % (t.read(X.F_AREA, 8), t.read(X.F_ROOM, 8),
                                                                   t.read(X.F_DOOR, 8)))
        finally:
            t.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
