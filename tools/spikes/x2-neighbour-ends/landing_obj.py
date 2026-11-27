#!/usr/bin/env python3
"""Spike (lane X2, the lead's ship landing of 2026-11-26): which OBJ tiles and OBJ palette rows 05-07 uses while the
hero stands there after the ship's landing, so the ship can be drawn without taking anything in use. Cold boot into the
landing's arrival (crossings/aria.json ship-landing) on the Samus playtest mode's image (MARS base), as the
ship-landing check builds it; answer Stay; then 120 frames walking left and right, the B button now and then.
Sampled every 4 frames: OAM (each shown entry's tiles by its size, the mapping DISPCNT bit 6 says, and its palette
row); at the end OBJ VRAM's non-zero tiles and OBJ palette's non-zero rows. Numbers only.

    python3 tools/spikes/x2-neighbour-ends/landing_obj.py [soma|samus]    # -> build/x2-measure/landing-<hero>.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import ship_swap as SS  # noqa: E402
import sram_trace as T  # noqa: E402

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
         (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def oam_use(t, one_d):
    raw = t.mem(0x07000000, 1024)
    tiles, rows, shown = set(), set(), 0
    for i in range(128):
        a0 = raw[8 * i] | raw[8 * i + 1] << 8
        a1 = raw[8 * i + 2] | raw[8 * i + 3] << 8
        a2 = raw[8 * i + 4] | raw[8 * i + 5] << 8
        if (a0 >> 8) & 3 == 2:                      # disabled (not affine, bit 9)
            continue
        w, h = SIZES.get((a0 >> 14, a1 >> 14), (8, 8))
        tw, th = w // 8, h // 8
        base = a2 & 0x3FF
        bpp8 = (a0 >> 13) & 1
        step = 2 if bpp8 else 1
        shown += 1
        for r in range(th):
            for c in range(tw):
                tiles.add((base + (r * tw + c) * step) if one_d else (base + r * 32 + c * step))
        rows.add(a2 >> 12 if not bpp8 else -1)
    return tiles, rows, shown


def main(argv):
    hero = argv[0] if argv else "soma"
    out = os.path.join(projconfig.BUILD, "x2-measure")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    opts = SS.mode_opts()
    img, _ = C.build_variant("landing-obj-" + hero, units="all", hero_units=True, cold_boot_arrival="aria:ship-landing",
                             cold_boot_hero=hero, **opts)
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    res = {"hero": hero}
    try:
        t.until(600, SS.A_SWAP_STATE + 5, 8, "==", SS.L_UP)
        t.run(20)
        t.keys("A")
        t.run(3)
        t.keys("none")
        t.run(60)
        one_d = bool(t.read(0x04000000, 16) & 0x40)
        res["obj_1d"] = one_d
        used, rows, most = set(), set(), 0
        for i in range(30):
            t.keys(("LEFT", "RIGHT", "B", "none")[(i // 4) % 4])
            t.run(4)
            u, r, n = oam_use(t, one_d)
            used |= u
            rows |= r
            most = max(most, n)
        t.keys("none")
        vram = t.mem(0x06010000, 0x8000)
        nonzero = [i for i in range(1024) if any(vram[32 * i:32 * i + 32])]
        pal = t.mem(0x05000200, 0x200)
        pal_rows = [r for r in range(16) if any(pal[32 * r:32 * r + 32])]

        def runs(xs):
            xs, out_ = sorted(xs), []
            for x in xs:
                if out_ and x == out_[-1][1] + 1:
                    out_[-1][1] = x
                else:
                    out_.append([x, x])
            return out_
        tab = t.mem(0x02012FF0, 17 * 8)              # Aria's OBJ slot table: bit 0 of each entry's first byte
        res["slots_in_use"] = [i for i in range(17) if tab[8 * i] & 1]
        res.update({"oam_entries_most": most, "oam_tiles": runs(used), "oam_rows": sorted(rows),
                    "vram_nonzero_tiles": runs(nonzero), "vram_nonzero_count": len(nonzero),
                    "palette_rows_nonzero": pal_rows, "room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]})
        t.shot(os.path.join(out, "landing-%s.png" % hero))
    finally:
        t.close()
    with open(os.path.join(out, "landing-%s.json" % hero), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
