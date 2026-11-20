#!/usr/bin/env python3
"""soma-pickups spike (research only, round 4): a station room loaded as Soma and looked at: the unit's pictures
(struct Px), MARS's RoomTanks, the room's set, the spot blocks' clipdata and BG1, the room's sprites, and screenshots
with Soma beside each seed spot. The hero image with --soma-pickups (as soma-canisters builds it); New as SOMA, the
probe's hand-over, Fusion's room load from the room's first door. Writes build/soma-pickups/room-look/<a>-<r>/.

    ROOMS=5/12,6/24 python3 tools/spikes/soma-pickups/room_look.py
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


def main():
    rooms = [tuple(int(v) for v in x.split("/")) for x in os.environ.get("ROOMS", "5/12").split(",")]
    base = os.path.join(projconfig.BUILD, "soma-pickups", "room-look")
    img_path, _ = C.build_variant("soma-room-look", units="all", front_end=True, hero_screen=True, hero_units=True,
                                  test_hooks="hero-probe", soma_pickups=K.SEED, **C.base_opts("mars"))
    img = open(img_path, "rb").read()
    seed = SP.load(K.SEED)
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(base, "tmp"), timeout=110)
    p.delta, p.pages = layout.load().aria_delta, {}
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        p.put_record(bytes(block), 320, 80)
        model = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival(K.ARRIVAL, model))
        p.fusion_lit()
        for area, room in rooms:
            out = os.path.join(base, "%d-%d" % (area, room))
            os.makedirs(out, exist_ok=True)
            door = K.door_into(img, area, room)
            r = {"door": door, "loaded": Q.load_room_from(t, area, door)}
            t.run(20)
            used, banner, ents = K.set_usage(t, img)
            r["set"] = ["%02x@%d" % e for e in ents]
            r["px"] = bytes(t.mem(K.PX, 0x10)).hex()
            r["room_tanks"] = bytes(t.mem(K.ROOM_TANKS, 12)).hex()
            spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
            r["sprites"] = [{"slot": i, "id": hex(spr[i * Q.SPR + 0x1D]), "pose": spr[i * Q.SPR + 0x24],
                             "status": hex(spr[i * Q.SPR] | spr[i * Q.SPR + 1] << 8),
                             "y": (spr[i * Q.SPR + 2] | spr[i * Q.SPR + 3] << 8) >> 6,
                             "x": (spr[i * Q.SPR + 4] | spr[i * Q.SPR + 5] << 8) >> 6}
                            for i in range(24) if spr[i * Q.SPR] & 1]
            r["spots"] = []
            for s in seed["spots"]:
                if (s["area"], s["room"]) != (area, room) or s.get("x") is None:
                    continue
                bx, by = s["x"], s["y"]
                sp = {"x": bx, "y": by, "gets": s["gets"], "clip": hex(Q.block(t, 0x18, bx, by)),
                      "bg1": hex(Q.block(t, 0x08, bx, by)), "idx": K.minor_index(img, area, room, bx, by)}
                sp["around"] = ["%d: " % yy + " ".join("%04x" % Q.block(t, 0x18, xx, yy) for xx in range(max(0, bx - 6), bx + 7))
                                for yy in range(max(0, by - 6), by + 4)]
                side = next((d for d in (-2, 2, -3, 3, -1, 1) if Q.block(t, 0x18, bx + d, by) == 0), -2)
                t.write(Q.F_X, 16, (bx + side) * 64 + 32)
                t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
                t.run(40)
                t.shot(os.path.join(out, "spot-%d-%d.png" % (bx, by)))
                sp["tank_vram"] = bytes(t.mem(0x06004A00, 0x180)).hex()
                sp["cn"] = bytes(t.mem(0x03006500, 0x20)).hex()      # pickups.c struct Cn (round 4, P12)
                sp["bg1_after"] = hex(Q.block(t, 0x08, bx, by))
                r["spots"].append(sp)
            json.dump(r, open(os.path.join(out, "look.json"), "w"), indent=1)
            print(area, room, json.dumps(r)[:1500])
    finally:
        t.close()


if __name__ == "__main__":
    main()
