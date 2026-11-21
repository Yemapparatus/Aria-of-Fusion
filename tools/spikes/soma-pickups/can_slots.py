#!/usr/bin/env python3
"""Lane P, round 6's playtest batch (m8-soma-pickups.md 47; the lead, 2026-11-21: "The soul canister in animals had a
broken graphic", "The canister at the bottom middle of Eastern Reservoir of upper sector 4 is graphically wrong",
"Elfin Robe label has the wrong color"). Which sprite graphics slot a standing canister holds (src/soma/pickups.c
struct Cn +1) against the slots the room's live sprites draw from (gSpriteData: each existing sprite's
spritesetGfxSlot, +0x1F, its id +0x1D) and against MARS's box (sprite 0x21) when a thing is taken in the same room.

    ROOMS=0/69,4/6,4/38 TAKE=4/38/42/5 python3 tools/spikes/soma-pickups/can_slots.py

The hero image with --soma-pickups (as box_look.py builds it); New as SOMA, the probe's hand-over; per room Fusion's room
load, Soma held two blocks left of its canister for 90 frames, then per frame for 60 more: struct Cn, the live sprites
and their slots, the colours of the canister's row; a picture. TAKE: in that room, a thing's spot touched while the
canister stands, then each frame of the box: its slot, the canister's slot and the box's row's colour 15. Output:
build/soma-pickups/can-slots/result.json and pictures.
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
import crossings  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

CN = 0x03006500
SPRITES, SPR = 0x03000140, 0x38


def live(t):
    out = []
    for i in range(24):
        a = SPRITES + SPR * i
        st = t.read(a, 16)
        if st & 1:
            out.append({"slot": i, "id": hex(t.read(a + 0x1D, 8)), "gfx": t.read(a + 0x1F, 8),
                        "pal": t.read(a + 0x20, 8), "x": t.read(a + 4, 16) // 64, "y": t.read(a + 2, 16) // 64,
                        "hidden": bool(st & 0x8000)})
    return out


def cn(t):
    b = bytes(t.mem(CN, 0x10))
    return {"on": b[0], "slot": b[1], "k": b[2], "bx": b[4], "by": b[5], "held": b[0xD], "entries": b[0xC],
            "copies": b[0xA] | b[0xB] << 8}


def main():
    rooms = [tuple(int(v) for v in x.split("/")) for x in os.environ.get("ROOMS", "0/69,4/6,4/38").split(",")]
    take = tuple(int(v) for v in os.environ.get("TAKE", "4/38/42/5").split("/")) if os.environ.get("TAKE", "x") else None
    out = os.path.join(projconfig.BUILD, "soma-pickups", "can-slots")
    os.makedirs(out, exist_ok=True)
    img_path, _ = C.build_variant("soma-can-slots", units="all", front_end=True, hero_screen=True, hero_units=True,
                                  test_hooks="hero-probe", soma_pickups=K.SEED, **C.base_opts("mars"))
    img = open(img_path, "rb").read()
    seed = SP.load()
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = layout.load().aria_delta, {}
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        p.put_record(bytes(t.mem(V.ARIA_PLAYER, 0x190)), 320, 80)
        model = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival(K.ARRIVAL, model))
        p.fusion_lit()
        for area, room in rooms:
            r = res["%d/%d" % (area, room)] = {}
            r["loaded"] = Q.load_room_from(t, area, K.door_into(img, area, room))
            t.run(5)
            c = cn(t)
            bx, by = c["bx"], c["by"]
            for f in range(90):
                t.write(Q.F_X, 16, (bx - 2) * 64 + 32)
                t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
                t.run(1)
            r["cn"] = cn(t)
            r["free"] = hex(K.set_free(t)) if hasattr(K, "set_free") else None
            r["live"] = live(t)
            s = r["cn"]["slot"]
            r["sharing"] = [x for x in r["live"] if s < 8 and x["gfx"] == s]
            if s < 8:
                r["row"] = [hex(t.read(0x05000200 + 32 * (8 + s) + 2 * i, 16)) for i in range(16)]
            t.shot(os.path.join(out, "%d-%d.png" % (area, room)))
            if take and (area, room) == take[:2]:
                tx, ty = take[2], take[3]
                frames = []
                for _ in range(3):
                    t.write(Q.F_X, 16, tx * 64 + 32)
                    t.write(Q.F_Y, 16, (ty + 1) * 64 - 1)
                    t.run(1)
                for f in range(200):
                    bn = [x for x in live(t) if x["id"] == "0x21"]
                    if bn:
                        g = bn[0]["gfx"]
                        frames.append({"f": f, "box_gfx": g, "cn_slot": cn(t)["slot"], "cn_held": cn(t)["held"],
                                       "c15": hex(t.read(0x05000200 + 32 * (8 + g) + 30, 16))})
                        if len(frames) == 60:
                            t.shot(os.path.join(out, "%d-%d-box.png" % (area, room)))
                    t.keys("A" if f % 40 == 39 and bn else "none")
                    t.run(1)
                r["take"] = frames[:3] + frames[55:62]
            print(json.dumps({k: v for k, v in r.items() if k not in ("live",)}))
    finally:
        t.close()
    json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
