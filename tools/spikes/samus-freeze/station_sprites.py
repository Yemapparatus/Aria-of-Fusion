#!/usr/bin/env python3
"""samus-freeze spike 2: Fusion's own sprites on the demo's station route (1/41, 1/2, 1/1), for a yardstick: a
sprite Fusion itself freezes, whose freeze can be measured against hers in the castle.

    python3 tools/spikes/samus-freeze/station_sprites.py

Prints every live sprite of each room (mf gSpriteData, 0x03000140, 24 x 0x38): id, health, pose, freeze timer,
properties, palette row, position. Output: build/samus-freeze/station/sprites.json. Spikes are evidence, not the
build.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import fusion_save as FS  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-freeze", "station")
SPRITES = 0x03000140


def sprites(t):
    out = []
    for i in range(24):
        d = t.mem(SPRITES + i * 0x38, 0x38)
        st = d[0] | d[1] << 8
        if not st & 1:
            continue
        out.append({"slot": i, "status": "0x%04X" % st, "y": d[2] | d[3] << 8, "x": d[4] | d[5] << 8,
                    "health": d[0x14] | d[0x15] << 8, "id": "0x%02X" % d[0x1D], "gfx": d[0x1F], "pal": d[0x20],
                    "pose": d[0x24], "coll": d[0x25], "props": "0x%02X" % d[0x34], "freeze": d[0x32],
                    "frozenoff": d[0x35], "box": [int.from_bytes(d[o:o + 2], "little", signed=True)
                                                 for o in (0x0A, 0x0C, 0x0E, 0x10)]})
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    base = "mars-demo"
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    img, _ = C.build_variant("freeze-station" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                             hero_units=True, links=W.LINKS, **opts)
    P, res = [], {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=90)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "New")
        res["1/41"] = sprites(t)
        res["equipment"] = list(t.mem(0x03001310, 0x10))
        t.shot(os.path.join(OUT, "1-41.png"))
        p.press("RIGHT", 2, 10)
        W.hold(p, "RIGHT", W.f_room(p, W.S1_NAV), 300, fire=False)
        p.run(30)
        res["1/2"] = sprites(t)
        t.shot(os.path.join(OUT, "1-2.png"))
        W.hold(p, "RIGHT", W.f_room(p, W.S1_SAVE), 300, fire=False)
        p.run(30)
        res["1/1"] = sprites(t)
        t.shot(os.path.join(OUT, "1-1.png"))
        res["room"] = [t.read(FS.AREA, 8), t.read(FS.ROOM, 8)]
    finally:
        t.close()
    res["problems"] = P
    with open(os.path.join(OUT, "sprites.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1)[:4000])


if __name__ == "__main__":
    main()
