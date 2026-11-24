"""Lane PB (m15-playtest-station.md 3; the lead, 2026-11-22: "Between a save and navigation room I think sector 2,
Soma"). The doors joining a save room (a PSPRITE_SAVE_PAD in a sprite list) and a navigation room (a
PSPRITE_NAVIGATION_PAD) on each Fusion base, read from the image's base ROM at run time (nothing kept), and for each
the door records on both sides (fusion_doors: its trigger box, its destination door and exit offset).

    python3 tools/spikes/m15-playtest-station/s2_hatches.py [vanilla|mars|mars-demo]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import soma_logic as L  # noqa: E402

SECTORS = ["Main Deck", "Sector 1", "Sector 2", "Sector 3", "Sector 4", "Sector 5", "Sector 6"]


def main(argv):
    base = argv[1] if len(argv) > 1 else "mars"
    rom = fusion_base.rom(base)
    saves = L.room_sprites(rom, "PSPRITE_SAVE_PAD")
    navs = L.room_sprites(rom, "PSPRITE_NAVIGATION_PAD")
    print("base", base)
    for a in range(7):
        ds = fusion_doors.doors(rom, a)
        sv = sorted(r for (aa, r) in saves if aa == a)
        nv = sorted(r for (aa, r) in navs if aa == a)
        print("%s: save rooms %s, navigation rooms %s" % (SECTORS[a], sv, nv))
        for d in ds:
            if d["room"] in sv or d["room"] in nv:
                dst = ds[d["dst_door"]] if d["dst_door"] < len(ds) else None
                if dst and ((d["room"] in sv and dst["room"] in nv) or (d["room"] in nv and dst["room"] in sv)):
                    print("   door %d room %d -> door %d room %d  %r" % (d["index"], d["room"], dst["index"],
                                                                         dst["room"], {k: d[k] for k in d
                                                                                       if k not in ("index",)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
