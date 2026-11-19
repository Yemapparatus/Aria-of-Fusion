#!/usr/bin/env python3
"""soma-pickups spike (research only): a station canister broken as Soma (src/soma/pickups.c P7, docs/design/
m8-soma-pickups.md 16), frame by frame, for looking at. The hero image with --soma-pickups (as soma-pickup-pictures);
New as SOMA, the probe's hand-over, Fusion's room load into ROOM (area/room/door/x/y, default Main Deck room 73's
canister), his position written into the spot's block; then per frame the unit's struct Cb, the box sprite's pose, the
OAM entries in OBJ tiles 0x3C0-0x3FF, a screenshot at chosen frames; A every 40 frames once the box shows. Writes
build/soma-pickups/break-station/<tag>/run.json and PNGs.

    ROOM=0/73/170/6/10 python3 tools/spikes/soma-pickups/break_station.py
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
import layout  # noqa: E402

SEED = "seeds/soma-pickups.json"
CB = 0x0201A000
SHOTS = {0, 1, 2, 4, 8, 12, 16, 24, 32, 40, 48, 56, 64, 72, 80, 96, 112, 128, 160, 200}
DIMS = {0: ([8, 16, 32, 64], [8, 16, 32, 64]), 1: ([16, 32, 32, 64], [8, 8, 16, 32]),
        2: ([8, 8, 16, 32], [16, 32, 32, 64])}


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def main():
    spec = [int(v) for v in os.environ.get("ROOM", "0/73/170/6/10").split("/")]
    area, room, door, bx, by = spec
    mut = os.environ.get("MUT", "")
    tag = "%d-%d%s" % (area, room, "-" + mut if mut else "")
    out = os.path.join(TOOLS, "..", "build", "soma-pickups", "break-station", tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-pickups"))
    img_path, info = C.build_variant("p7-try" + ("-" + mut if mut else ""), units="all", front_end=True,
                                     hero_screen=True, hero_units=True, test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={mut: 1} if mut else None, **C.base_opts("mars"))
    p = Play(img_path, out, "tmp")
    t = p.t
    rows = []
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        p.put_record(bytes(block), 100, 80)
        model = crossings.resolve(crossings.load(), layout.load())
        p.exit_to(crossings.parse_arrival("fusion:s4-s5-tube-s4", model))
        p.fusion_lit()
        got = Q.load_room_from(t, area, door)
        print("loaded", got)
        t.run(20)
        t.shot(os.path.join(out, "before.png"))
        for _ in range(3):
            t.write(Q.F_X, 16, bx * 64 + 32)
            t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
            t.run(1)
        touched = None
        for f in range(900):
            if touched is None and t.read(Q.LAST_TANK, 16):
                touched = f
            cb = t.mem(CB, 0x300)
            spr = t.mem(Q.SPRITES, 24 * 0x38)
            ban = [(i, spr[i * 0x38 + 0x24], spr[i * 0x38] | spr[i * 0x38 + 1] << 8, spr[i * 0x38 + 0x2E])
                   for i in range(24) if spr[i * 0x38] & 1 and spr[i * 0x38 + 0x1D] == 0x21]
            oam = t.mem(0x07000000, 1024)
            ents = []
            for i in range(128):
                a0, a1, a2 = (oam[i * 8 + k] | oam[i * 8 + k + 1] << 8 for k in (0, 2, 4))
                if (a0 & 0x300) == 0x200 or (a2 & 0x3FF) < 0x3C0:
                    continue
                ents.append([i, a1 & 0x1FF, a0 & 0xFF, DIMS[a0 >> 14][0][a1 >> 14], a2 & 0x3FF, a2 >> 12,
                             (a1 >> 12) & 3])
            souls = []
            for k in range(cb[1]):
                s = cb[0xA0 + 32 * k:0xA0 + 32 * k + 32]
                souls.append({"x": s32(int.from_bytes(s[0:4], "little")) / 65536,
                              "y": s32(int.from_bytes(s[4:8], "little")) / 65536,
                              "spd": int.from_bytes(s[0x10:0x14], "little") / 65536,
                              "ang": s[0x14] | s[0x15] << 8, "turn": s[0x16] | s[0x17] << 8,
                              "age": s[0x18] | s[0x19] << 8, "st": s[0x1A], "var": s[0x1B], "new": s[0x1C]})
            rows.append({"f": f, "touched": touched, "on": cb[0], "n": cb[1], "launched": cb[2], "arrived": cb[3],
                         "t": cb[4] | cb[5] << 8, "held": cb[8], "puffs": cb[9], "sparks": cb[0xA] | cb[0xB] << 8,
                         "bursts": cb[0xC], "cells": cb[0xD], "palN": cb[0xE], "failed": cb[0xF],
                         "lastSong": cb[0x26] | cb[0x27] << 8, "songs": cb[0x28], "pmt": t.read(0x03001348, 16), "heldFrames": cb[0x2E], "heldPose": cb[0x2F],
                         "banner": ban, "ents": ents, "souls": souls,
                         "maxErr2": cb[0x1C] | cb[0x1D] << 8, "xy": [t.read(Q.F_X, 16) / 4, t.read(Q.F_Y, 16) / 4]})
            if touched is not None and (f - touched) in SHOTS:
                t.shot(os.path.join(out, "f%03d.png" % (f - touched)))
            if touched is not None and f > touched + 5 and not t.read(Q.LAST_TANK, 16):
                break
            boxed = ban and ban[0][1] == 0x18
            t.keys("A" if boxed and f % 40 == 20 else "none")
            t.run(1)
        res = {"rows": rows, "cb": t.mem(CB, 0x800).hex(), "pal15": t.mem(0x050003E0, 32).hex(),
               "tiles": t.mem(0x06010000 + 32 * 0x3C0, 64 * 32).hex()}
    finally:
        t.close()
    with open(os.path.join(out, "run.json"), "w") as fh:
        json.dump(res, fh)
    for r in rows:
        if r["touched"] is None:
            continue
        if (r["f"] - r["touched"]) % 4 == 0 or r["arrived"] != rows[r["f"] - 1]["arrived"]:
            print("f%3d t%3d on%d held%d ban%s pmt%d L%d A%d puffs%d sparks%d bursts%d song%d ents%d souls %s" % (
                r["f"] - r["touched"], r["t"], r["on"], r["held"], r["banner"], r["pmt"], r["launched"], r["arrived"],
                r["puffs"], r["sparks"], r["bursts"], r["lastSong"], len(r["ents"]),
                ["(%.0f,%.0f %.2f %d)" % (s["x"], s["y"], s["spd"], s["st"]) for s in r["souls"]]))
    print("cells", rows[-1]["cells"], "palN", rows[-1]["palN"], "failed", rows[-1]["failed"], "maxErr2",
          rows[-1]["maxErr2"])


if __name__ == "__main__":
    main()
