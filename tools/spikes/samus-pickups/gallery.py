#!/usr/bin/env python3
"""samus-pickups spike (m7, evidence): every Fusion item of the table as the castle draws it. On the check's mode image
(cold-boot arrival, Samus), Aria's room request puts her beside one pickup of each kind (the first row of the seed
that names it; a soul canister's item is made by breaking the canister, so for those the canister is shot first),
and the 32 x 32 px around the item are cut out of the screen. Writes build/samus-pickups/gallery.png (zoom 3, in the
seed's order of items) and gallery.json. Two sessions, each under a minute.

    python3 tools/spikes/samus-pickups/gallery.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_pickups as K  # noqa: E402
import layout  # noqa: E402
import samus_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402
import title_art  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-pickups")


def wanted():
    seed, firsts = SP.load(), {}
    rows = {(r["room"], r["x"], r["y"]): r for r in SP.rom_pickups()}
    for s in seed["pickups"]:
        if s["gets"] not in firsts:
            firsts[s["gets"]] = dict(s, flag=rows[(s["room"], s["x"], s["y"])]["flag"],
                                     canister=rows[(s["room"], s["x"], s["y"])]["subtype"] >= 6)
    return list(firsts.values())


def session(img, ours, items, tag):
    delta = layout.load().aria_delta
    t = T.Tracer(img, os.path.join(OUT, "tmp-gal-" + tag), timeout=60)
    P, got = [], []
    p = K.SB_.AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        for _ in range(300):
            t.run(3)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        t.write(K.EQ + 0, 16, 999)
        t.write(K.EQ + 2, 16, 999)
        for it in items:
            room = (int(it["room"][:2]), int(it["room"][3:]))
            side = -24 if it["x"] > 40 else 24
            K.to_room(p, t, True, room, (it["x"] + side, it["y"]))
            t.run(6)
            e = None
            if it["canister"]:
                can = next((x for x in K.pool(t, delta, ours) if x["flag"] == it["flag"]), None)
                if can:
                    K.SB_.hit_one(t, K.P0 + can["slot"] * K.SLOT, True, 90)
                    t.keys("none")
                    t.run(30)
            e = next((x for x in K.pool(t, delta, ours) if x["flag"] == it["flag"] and x["upd"] == "ours"), None)
            png = os.path.join(OUT, "gal-%s.png" % it["gets"].replace(" ", "-"))
            t.shot(png)
            got.append({"gets": it["gets"], "room": it["room"], "entity": e, "png": png})
    finally:
        t.close()
    return got, P


def main():
    C.set_out(os.path.join(OUT, "check-images"))
    img, info = C.build_variant("pickups-samus-mars-demo", units="all", cold_boot_arrival="aria:castle-corridor-00-00",
                                hero_units=True, fusion_base="mars-demo", cold_boot_hero="samus", samus_pickups=K.SEED)
    ours = K._symbol(os.path.join(ROOT, info["units"]["samus"]["elf"]), "sm_pk_update")
    items = wanted()
    half = (len(items) + 1) // 2
    a, pa = session(img, ours, items[:half], "a")
    b, pb = session(img, ours, items[half:], "b")
    got = a + b
    tiles = []
    for g in got:
        e = g["entity"]
        _, _, rows = title_art.read_png(g["png"])
        if e:
            x0, y0 = max(0, min(240 - 32, e["sx"] - 16)), max(0, min(160 - 32, e["sy"] - 20))
            tiles.append([r[x0:x0 + 32] for r in rows[y0:y0 + 32]])
        else:
            tiles.append([[(255, 0, 255)] * 32 for _ in range(32)])
    cols = 7
    sheet = []
    for r0 in range(0, len(tiles), cols):
        row_tiles = tiles[r0:r0 + cols] + [[[(0, 0, 0)] * 32 for _ in range(32)]] * (cols - len(tiles[r0:r0 + cols]))
        for y in range(32):
            line = []
            for tl in row_tiles:
                line += tl[y] + [(0, 0, 0)] * 2
            sheet.append(line)
        sheet.append([(0, 0, 0)] * len(sheet[-1]))
        sheet.append([(0, 0, 0)] * len(sheet[-1]))
    title_art.write_png(os.path.join(OUT, "gallery.png"), sheet, 3)
    json.dump({"items": [{k: v for k, v in g.items() if k != "png"} for g in got], "problems": pa + pb},
              open(os.path.join(OUT, "gallery.json"), "w"), indent=1, default=str)
    for g in got:
        print(g["gets"], g["room"], "drawn" if g["entity"] else "MISSING", g["entity"] and (g["entity"]["sx"],
                                                                                          g["entity"]["sy"]))


if __name__ == "__main__":
    main()
