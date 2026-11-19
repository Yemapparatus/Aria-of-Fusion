#!/usr/bin/env python3
"""soma-pickups spike (research only): how Aria draws its own room pickups, for the station's item spots
(docs/design/m8-soma-pickups.md 15). Soma on a cold-boot arrival into the castle (Aria's own hero), Aria's room request
into 00-05 (an item and a soul canister) and 01-06 (a weapon); per room, every pickup-pool entity (update, cell,
position), every OAM entry near one, the OBJ palette and the OBJ tiles those entries draw; a screenshot. Then, in the
user's Aria ROM: where the rows those entries use are stored (addresses only), and every item's icon id and palette
from Aria's three item tables (cvaos sub_08044054: consumables 0x08505B3C + 16 n, weapons 0x08505D3C + 28 n, armour
0x085063B0 + 20 n; icon +2, palette +3). Writes build/soma-pickups/aria-icons/icons.json. Nothing of the ROM is
written anywhere else.

    python3 tools/spikes/soma-pickups/aria_icons.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import samus_breakables as SB  # noqa: E402
from aria_dump import oam_entries  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(TOOLS, "..", "build", "soma-pickups", "aria-icons")
P0, SLOT = 0x020004E4, 0x84
POOL = range(0x49, 0xD0)
TABLES = {"item": (0x08505B3C, 16, 32), "weapon": (0x08505D3C, 28, 59), "armor": (0x085063B0, 20, 45)}
DIMS = {0: ([8, 16, 32, 64], [8, 16, 32, 64]), 1: ([16, 32, 32, 64], [8, 8, 16, 32]),
        2: ([8, 8, 16, 32], [16, 32, 32, 64])}


def sx(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    os.makedirs(OUT, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-pickups"))
    img, _ = C.build_variant("aria-icons", units="all", cold_boot_arrival="aria:castle-corridor-00-00",
                             cold_boot_hero="soma", hero_units=True, **C.base_opts("mars"))
    delta = layout.load().aria_delta
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=60)
    p = AP.Play(t, [])
    res = {"rooms": {}}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        for _ in range(300):
            t.run(3)
            if t.read(0x02000064, 8) == 1 and t.read(P0, 32):
                break
        for room, at in (((0, 5), (215, 300)), ((1, 6), (420, 120))):
            name = "%02d-%02d" % room
            ok = SB.to_room(p, t, False, room, at)
            t.run(20)
            ents = []
            for e in POOL:
                d = t.mem(P0 + e * SLOT, SLOT)
                upd = int.from_bytes(d[0:4], "little")
                if not upd:
                    continue
                ents.append({"slot": e, "upd": "0x%08X" % ((upd & ~1) - delta if upd >= 0x08800000 else upd & ~1),
                             "sx": sx(d[0x42] | d[0x43] << 8), "sy": sx(d[0x46] | d[0x47] << 8),
                             "cell": d[0x10], "flag": d[0x30] | d[0x31] << 8, "b36": d[0x36],
                             "b1c": d[0x1C], "raw": d[:0x84].hex()})
            oam = oam_entries(t.mem(0x07000000, 1024))
            near = [o for o in oam if any(abs(((o["x"] + 256) % 512 - 256) - e["sx"]) < 40 and
                                          abs(((o["y"] + 64) % 256 - 64) - e["sy"]) < 48 for e in ents)]
            pal = t.mem(0x05000200, 512)
            tiles = {}
            for o in near:
                o["w"], o["h"] = DIMS[o["shape"]][0][o["size"]], DIMS[o["shape"]][1][o["size"]]
                for ty in range(o["h"] // 8):
                    for tx in range(o["w"] // 8):
                        n = o["tile"] + ty * 32 + tx          # Aria's OBJ mapping is 2D (DISPCNT bit 6 clear)
                        tiles["%03X" % n] = t.mem(0x06010000 + 32 * n, 32).hex()
            res["rooms"][name] = {"entered": ok, "ents": ents, "oam": near, "dispcnt": t.read(0x04000000, 16),
                                  "obj_pal": pal.hex(), "tiles": tiles}
            t.shot(os.path.join(OUT, "%s.png" % name))
    finally:
        t.close()
    rom = open(C.rom("aria"), "rb").read()
    for name, r in res["rooms"].items():
        pal = bytes.fromhex(r["obj_pal"])
        r["rows_found"] = {}
        for row in sorted({o["pal"] for o in r["oam"]}):
            want = pal[32 * row + 2:32 * row + 32]          # colour 0 may differ in the ROM's copy
            at, hits = 0, []
            while len(hits) < 8:
                k = rom.find(want, at)
                if k < 0:
                    break
                hits.append("0x%08X" % (0x08000000 + k - 2))
                at = k + 1
            r["rows_found"][row] = hits
    res["items"] = {kind: [[rom[base - 0x08000000 + size * i + 2], rom[base - 0x08000000 + size * i + 3]]
                           for i in range(n)] for kind, (base, size, n) in TABLES.items()}
    with open(os.path.join(OUT, "icons.json"), "w") as f:
        json.dump(res, f, indent=1)
    for name, r in res["rooms"].items():
        print(name, "entered" if r["entered"] else "NOT entered", "dispcnt 0x%04X" % r["dispcnt"])
        for e in r["ents"]:
            print("  ent", e["slot"], e["upd"], e["sx"], e["sy"], "cell", e["cell"], "flag", e["flag"], "b36", e["b36"],
                  "b1c", e["b1c"])
        for o in r["oam"]:
            print("  oam", o["i"], "tile 0x%03X" % o["tile"], "pal", o["pal"], "prio", o["prio"],
                  "%dx%d" % (o["w"], o["h"]), "at", o["x"], o["y"], "hflip", o["hflip"])
        print("  rows found", r["rows_found"])
    for kind, v in res["items"].items():
        print(kind, "palettes", sorted({q for _, q in v}), "icons", [i for i, _ in v])


if __name__ == "__main__":
    main()
