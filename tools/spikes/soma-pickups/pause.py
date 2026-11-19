#!/usr/bin/env python3
"""soma-pickups spike (research only): what Fusion's pause screen does to a station item spot's picture while Soma is
the hero (docs/design/m8-soma-pickups.md 15). The soma-pickup-pictures check's image: New with SOMA, the probe's
hand-over to the station (his record from Aria's player block), Fusion's room load into Main Deck room 73 (a canister
spot); then START (his page), 40 frames, START again, and per frame for 40 frames: whether room slot 0's tiles are
still the picture, whether the spare row holds Aria's row 6, MARS's SubGameMode1, and a screenshot at frames 0, 3, 6
and 20. Writes build/soma-pickups/pause/pause.json.

    python3 tools/spikes/soma-pickups/pause.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_pickup_pictures as PP  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
import crossings  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402

OUT = os.path.join(TOOLS, "..", "build", "soma-pickups", "pause")


def main():
    os.makedirs(OUT, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-pickups"))
    img_path, info = C.build_variant("soma-pickup-pictures", units="all", front_end=True, hero_screen=True,
                                     hero_units=True, test_hooks="hero-probe", soma_pickups=PP.SEED,
                                     **C.base_opts("mars"))
    img = open(img_path, "rb").read()
    p = Play(img_path, OUT, "tmp")
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        row6 = [int.from_bytes(img[SP.ARIA_OBJ_ROWS[6] + layout.load().aria_delta - 0x08000000 + 2 * i:][:2], "little")
                for i in range(16)]
        p.put_record(bytes(t.mem(V.ARIA_PLAYER, 0x190)), 100, 80)
        model = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival(PP.ARRIVAL, model))
        p.fusion_lit()
        res["loaded"] = Q.load_room_from(t, 0, 170)
        t.run(30)
        want = bytes(t.mem(PP.SLOT_VRAM, 0x80))
        row = PP.alt_row(t)
        res["row"] = row
        t.keys("START")
        t.run(3)
        t.keys("none")
        t.run(40)
        t.shot(os.path.join(OUT, "paused.png"))
        res["paused"] = {"tiles": bytes(t.mem(PP.SLOT_VRAM, 0x80)) == want, "row": PP.pal_row(t, row)[1:] == row6[1:],
                         "sub1": t.read(0x03000BE0, 16)}
        t.keys("START")
        t.run(3)
        t.keys("none")
        res["after"] = []
        for f in range(60):
            t.run(1)
            res["after"].append([f, bytes(t.mem(PP.SLOT_VRAM, 0x80)) == want, PP.pal_row(t, row)[1:] == row6[1:],
                                 t.read(0x03000BE0, 16), t.read(0x02035400 + 32 * row + 2, 16) == row6[1]])
            if f in (0, 3, 6, 20, 40):
                t.shot(os.path.join(OUT, "after-%02d.png" % f))
    finally:
        t.close()
    with open(os.path.join(OUT, "pause.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "after"}))
    for a in res["after"]:
        print(a)


if __name__ == "__main__":
    main()
