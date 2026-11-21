#!/usr/bin/env python3
"""soma-pickups spike (research only, round 4): the pickup box looked at, page by page (src/soma/pickups.c message,
box_frame; docs/design/m8-soma-pickups.md 23). The hero image with --soma-pickups (as soma-canisters builds it); New as
SOMA, the probe's hand-over, then for each SPOT (area/room/x/y) Fusion's room load, his position on the spot, and once
the box waits: a screenshot and its text (TX) per page, A pressed to turn or close. Writes
build/soma-pickups/box-look/<a>-<r>-p<k>.png and box.json.

    SPOTS=0/71/6/9,2/54/9/14 python3 tools/spikes/soma-pickups/box_look.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_pickups import decode, strike  # noqa: E402
import crossings  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

TX = 0x0201AE80


def main():
    spots = [tuple(int(v) for v in x.split("/")) for x in os.environ.get("SPOTS", "0/71/6/9").split(",")]
    out = os.path.join(projconfig.BUILD, "soma-pickups", "box-look")
    os.makedirs(out, exist_ok=True)
    img_path, _ = C.build_variant("soma-box-look", units="all", front_end=True, hero_screen=True, hero_units=True,
                                  test_hooks="hero-probe", soma_pickups=K.SEED, **C.base_opts("mars"))
    img = open(img_path, "rb").read()
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = layout.load().aria_delta, {}
    t = p.t
    res = []
    try:
        p.new()
        p.wait_aria()
        p.put_record(bytes(t.mem(V.ARIA_PLAYER, 0x190)), 320, 80)
        model = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival(K.ARRIVAL, model))
        p.fusion_lit()
        for area, room, bx, by in spots:
            r = {"spot": [area, room, bx, by], "pages": []}
            r["loaded"] = Q.load_room_from(t, area, K.door_into(img, area, room))
            t.run(10)
            k = [j for j in range(3) if t.read(K.ROOM_TANKS + 4 * j + 2, 8) == K.minor_index(img, area, room, bx, by)]
            if k and Q.block(t, 0x18, bx, by) in (0x64, 0x65, 0x66, 0x69, 0x6A, 0x6B):   # hidden: as RevealTank
                data, stride = t.read(Q.LAYERS + 0x18, 32), t.read(Q.LAYERS + 0x18 + 4, 16)
                t.write(data + 2 * (by * stride + bx), 16, 0x801C + k[0])
            # round 6's batch: the spot as it stands (he two blocks off), then taken as a player takes it (since round 5
            # a canister breaks by a hit: strike; a single thing by his touch)
            for _ in range(20):
                t.write(Q.F_X, 16, (bx - 2) * 64 + 32)
                t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
                t.run(1)
            t.shot(os.path.join(out, "%d-%d-spot.png" % (area, room)))
            r["strike"] = strike(t, bx, by)
            page, waited = 0, 0
            for f in range(1500):
                spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
                b = [i for i in range(24) if spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == 0x21]
                if not b:
                    if page:
                        break
                    t.run(1)
                    continue
                pose, wy = spr[b[0] * Q.SPR + 0x24], spr[b[0] * Q.SPR + 6] | spr[b[0] * Q.SPR + 7] << 8
                pk = t.read(0x0300640E, 8)
                if pose == 0x18 and wy == 0 and (pk & 0x7F) in (0, 1, 8):
                    waited += 1
                    if waited == 5:
                        page += 1
                        slot = spr[b[0] * Q.SPR + 0x1F] & 7
                        r["pages"].append({"text": decode([t.read(TX + 2 * i, 16) for i in range(126)]),
                                           "pk_page": pk, "row": 8 + slot,
                                           "c15": hex(t.read(0x05000200 + 32 * (8 + slot) + 30, 16))})
                        t.shot(os.path.join(out, "%d-%d-p%d.png" % (area, room, page)))
                        t.keys("A")
                        t.run(4)
                        t.keys("none")
                        waited = 0
                        continue
                t.run(1)
            t.keys("none")
            t.run(10)
            r["c15_after"] = hex(t.read(0x05000200 + 32 * r["pages"][0]["row"] + 30, 16)) if r["pages"] else None
            res.append(r)
            print(json.dumps(r))
    finally:
        t.close()
    json.dump(res, open(os.path.join(out, "box.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
