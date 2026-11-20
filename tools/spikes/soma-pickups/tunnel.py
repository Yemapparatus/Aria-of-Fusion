#!/usr/bin/env python3
"""Lane P, round 5 (m8-soma-pickups.md 35): whether Soma breaks the two beam blocks inside Main Deck room 14's one-block
passage today (before his slide breaks them), from the passage's mouth on the left. The logic's slide rule
(tools/soma_logic.py SLIDE_BREAKS) says a beam block met sliding in a one-block passage, with no room to stand where he
comes from, needs his slide; this probe says whether anything else of his reaches them there.

    python3 tools/spikes/soma-pickups/tunnel.py [WEAPON]     (WEAPON: Aria's weapon index; default his record's)

The hero image with --soma-pickups (as soma-kago builds it), the probe's hand-over with his record from Aria's player
block, Fusion's room load into Main Deck room 14 from its left door. Then, for each try, the passage's blocks put back
(the room loaded again), Soma held in the air at the mouth (his feet at row 5, so his body fills rows 4 and 5, beside
the pillar's left face at x 26), facing right, and: a swing (B), from the block's middle and 3 px nearer the face; the
Winged Skeleton's spear (UP+B), from there and a block further back. After each, the clip values at (27, 4) and (28, 4) (0 once broken). Output:
build/soma-pickups/tunnel/result.json and pictures there. One tracer session, under a minute.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
from emu_checks.soma_canisters import ARRIVAL, door_into, SEED  # noqa: E402
from emu_checks.soma_pickups import REC  # noqa: E402

import crossings  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

AREA, ROOM, DOOR_X = 0, 14, 2
BLOCKS = ((27, 4), (28, 4))
C_SOUL = 0x03006205                           # combat.c struct Cmb +5: the red soul equipped


def clip(t, x, y):
    data, stride = t.read(Q.LAYERS + 0x18, 32), t.read(Q.LAYERS + 0x18 + 4, 16)
    return t.read(data + 2 * (y * stride + x), 16)


def main(argv):
    out = os.path.join(projconfig.ROOT, "build", "soma-pickups", "tunnel")
    os.makedirs(out, exist_ok=True)
    img_path, _ = C.build_variant("soma-tunnel-probe", units="all", front_end=True, hero_screen=True,
                                  hero_units=True, test_hooks="hero-probe", soma_pickups=SEED, **C.base_opts("mars"))
    img = open(img_path, "rb").read()
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = layout.load().aria_delta, {}
    t = p.t
    res = {"tries": []}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        if len(argv) > 1:
            block[0x0C] = int(argv[1], 0)
        res["weapon"] = block[0x0C]
        p.put_record(bytes(block), 320, 200)
        m = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival(ARRIVAL, m))
        door = door_into(img, AREA, ROOM)
        for name, keys, x in (("swing", "B", 25), ("swing-closer", "B", 25), ("spear", "UP+B", 25),
                              ("spear-back", "UP+B", 24)):
            loaded = Q.load_room_from(t, AREA, door)
            t.run(20)
            r = {"try": name, "loaded": loaded, "before": [clip(t, *b) for b in BLOCKS]}
            if name.startswith("spear"):
                t.write(C_SOUL, 8, 1)
                t.write(REC + 0x10 + 0x0D, 8, 1)
            px = x * 64 + (44 if name == "swing-closer" else 32)
            for f in range(40):              # held at the mouth, facing right
                t.write(Q.F_X, 16, px)
                t.write(Q.F_Y, 16, 6 * 64 - 1)
                if f == 2:
                    t.keys("RIGHT")
                elif f == 4:
                    t.keys(keys)
                elif f == 6:
                    t.keys("none")
                t.run(1)
                if f == 12:
                    t.shot(os.path.join(out, "%s.png" % name))
            r["after"] = [clip(t, *b) for b in BLOCKS]
            r["ws_box"] = [t.read(0x0300658C + 2 * i, 16) for i in range(4)]
            res["tries"].append(r)
            print(r)
    finally:
        t.close()
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv)
