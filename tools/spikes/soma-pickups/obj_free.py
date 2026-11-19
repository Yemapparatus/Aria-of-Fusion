#!/usr/bin/env python3
"""soma-pickups spike (research only): which OBJ tiles and OBJ palette rows the station leaves unused while Soma is the
hero, in the rooms where a canister of souls can be broken (docs/design/m8-soma-pickups.md 16, P7). The hero image with
--soma-pickups (as soma-pickup-pictures builds it); New as SOMA, the probe's hand-over to the station; then Fusion's own
room load into each room of the seed's tank spots that hold souls, 90 frames there; every frame, every OAM entry shown
(not hidden): its palette row and the OBJ tiles it covers (Fusion maps OBJ tiles 2D, 32 a row). Also, per room, the
OBJ palette, and in the image the OBJ tiles of Fusion's common sprite sheet (mf sCommonSpritesGfx, loaded at OBJ tile
0x40, 14 rows of 32 tiles) that are blank. Writes build/soma-pickups/obj-free/free.json and prints the tiles and rows no
entry used.

    python3 tools/spikes/soma-pickups/obj_free.py [FIRST LAST]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
import crossings  # noqa: E402
import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402

OUT = os.path.join(TOOLS, "..", "build", "soma-pickups", "obj-free")
SEED = "seeds/soma-pickups.json"
DIMS = {0: ([8, 16, 32, 64], [8, 16, 32, 64]), 1: ([16, 32, 32, 64], [8, 8, 16, 32]),
        2: ([8, 8, 16, 32], [16, 32, 32, 64])}
COMMON = 0x083E419C          # mf hud/common.gfx (database.json), 0x3800 bytes at OBJ tile 0x40


def rooms():
    seed = SP.load(SEED)
    gets = SP.resolve_gets(seed, SP.aria_rom())
    out = []
    for r, g in zip(seed["spots"], gets):
        if g and g[0][0] in SP.SOUL_KINDS and r.get("x") is not None:
            out.append((r["area"], r["room"]))
    return sorted(set(out))


def door_into(rom, area, room):
    for d in fusion_doors.doors(rom, area):
        if d["room"] == room:
            return d["index"]
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-pickups"))
    img_path, info = C.build_variant("obj-free", units="all", front_end=True, hero_screen=True, hero_units=True,
                                     test_hooks="hero-probe", soma_pickups=SEED, **C.base_opts("mars"))
    img = open(img_path, "rb").read()
    rom = fusion_base.rom("mars")
    rl = rooms()
    a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, len(rl))
    rl = rl[a:b]
    common = img[COMMON - 0x08000000:COMMON - 0x08000000 + 0x3800]
    blank = [0x40 + i for i in range(0x1C0) if not any(common[32 * i:32 * i + 32])]
    used_tiles, used_rows, res = {}, {}, {"rooms": {}, "blank_common": blank}
    p = Play(img_path, OUT, "tmp")
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        p.put_record(bytes(block), 100, 80)
        model = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival("fusion:s4-s5-tube-s4", model))
        p.fusion_lit()
        for area, room in rl:
            door = door_into(rom, area, room)
            got = Q.load_room_from(t, area, door)
            r = {"door": door, "loaded": got, "rows": {}, "tiles": {}}
            for f in range(90):
                oam = t.mem(0x07000000, 1024)
                for i in range(128):
                    a0, a1, a2 = (oam[i * 8 + k] | oam[i * 8 + k + 1] << 8 for k in (0, 2, 4))
                    if (a0 & 0x300) == 0x200:
                        continue
                    w, h = DIMS[a0 >> 14][0][a1 >> 14], DIMS[a0 >> 14][1][a1 >> 14]
                    if a0 & 0x100:
                        pass
                    tile, row = a2 & 0x3FF, a2 >> 12
                    r["rows"][row] = r["rows"].get(row, 0) + 1
                    used_rows[row] = used_rows.get(row, 0) + 1
                    for ty in range(h // 8):
                        for tx in range(w // 8):
                            n = (tile + ty * 32 + tx) & 0x3FF
                            r["tiles"][n] = r["tiles"].get(n, 0) + 1
                            used_tiles.setdefault(n, set()).add(row)
                t.run(1)
            r["obj_pal"] = t.mem(0x05000200, 512).hex()
            r["tiles"] = sorted(r["tiles"])
            res["rooms"]["%d/%d" % (area, room)] = r
            t.shot(os.path.join(OUT, "%d-%d.png" % (area, room)))
            print("room %d/%d door %r loaded %r rows %s" % (area, room, door, got, sorted(r["rows"])))
    finally:
        t.close()
    free = [n for n in blank if n not in used_tiles]
    res["used_rows"] = {str(k): v for k, v in sorted(used_rows.items())}
    res["used_tiles"] = {"0x%03X" % k: sorted(v) for k, v in sorted(used_tiles.items())}
    res["blank_common_unused"] = free
    with open(os.path.join(OUT, "free-%d-%d.json" % (a, b)), "w") as fh:
        json.dump(res, fh, indent=1)
    print("rows used:", res["used_rows"])
    print("blank common tiles never used: %d" % len(free), ["0x%03X" % n for n in free])
    rows_tiles = {}
    for n, rs in used_tiles.items():
        rows_tiles.setdefault(n >> 5, set()).add(n)
    for tr in sorted(rows_tiles):
        print("tile row %2d (0x%03X): %d tiles used" % (tr, tr * 32, len(rows_tiles[tr])))


if __name__ == "__main__":
    main()
