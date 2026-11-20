#!/usr/bin/env python3
"""soma-mode spike (research only): the splash entering and leaving water, Samus against Soma (the lead, 2026-11-20:
"Water has no splash animation"; m8-soma-engine-r5.md 12).

The hero checks' image (front end, hero question, both hero units, hero-probe). New as HERO (soma or samus), a hand-over
to the Main Deck's docking hall (arrival 2), water given to the room 40 px over its floor (soma-water's way: the room
entry's bg0 property, effect line and damaging effect, and gEffectYPosition poked); the body put 60 px over the floor
at rest; it falls in; then A (a jump out of the water) held 16 frames. Per frame: the body's place, pose, Fusion's
gPreviousYPosition, its two environmental effects (mf gSamusEnvironmentalEffects at IWRAM 0x030012F0, 0x10 each: effect,
animation counter, frame, ..., x, y, OAM frame pointer), and the OAM entries using OBJ tiles of Fusion's effects
(their tile and place). Writes build/soma-mode/splash-<HERO>/splash.json.

    HERO=samus python3 tools/spikes/soma-mode/splash.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks.soma_life import Play, F_X, F_Y, SAMUS  # noqa: E402

HALL = 0x0002
ROOM_ENTRY, EFFECT_Y = 0x030000A4, 0x03000044
ENV, PREV_Y = 0x030012F0, 0x03001344
FLOOR_Y = 11 * 64 - 1


def env(t):
    out = []
    for i in range(2):
        b = bytes(t.mem(ENV + 0x10 * i, 0x10))
        out.append((b[0], b[1], b[2], b[6], b[8] | b[9] << 8, b[10] | b[11] << 8,
                    "%08X" % int.from_bytes(b[12:16], "little")))
    return out


def main():
    hero = os.environ.get("HERO", "soma")
    out = os.path.join(TOOLS, "..", "build", "soma-mode", "splash-" + hero)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-mode"))
    defs = {d: 1 for d in os.environ.get("DEFINES", "").split(",") if d}
    img, _ = C.build_variant("splash-spike" + ("-" + "-".join(sorted(defs)) if defs else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                             defines=defs or None)
    p = Play(img, out, "tmp-s")
    t = p.t
    rows = []
    res = {"hero": hero}
    try:
        p.new(soma=hero == "soma")
        p.wait_aria() if hero == "soma" else t.run(200)
        res["exit"] = p.exit_to(HALL)
        res["lit"] = p.fusion_lit()
        t.write(F_X, 16, 200 * 4)
        t.write(F_Y, 16, FLOOR_Y)
        t.run(30)
        floor = FLOOR_Y
        surface = floor + 1 - 40 * 4
        t.write(ROOM_ENTRY + 1, 8, t.read(ROOM_ENTRY + 1, 8) or 1)
        t.write(ROOM_ENTRY + 0x12, 16, surface)
        t.write(ROOM_ENTRY + 0x14, 8, 1)
        t.write(EFFECT_Y, 16, surface)
        t.run(5)
        res.update(floor=floor, surface=surface)
        t.write(F_X, 16, 200 * 4)
        t.write(F_Y, 16, floor - 60 * 4)
        for f, k in [(i, "none") for i in range(70)] + [(70 + i, "A") for i in range(16)] + \
                    [(86 + i, "none") for i in range(60)]:
            t.keys(k)
            t.run(1)
            d = bytes(t.mem(SAMUS, 0x30))
            oam = bytes(t.mem(0x07000000, 0x400))
            fx = []
            for i in range(128):
                a0, a1, a2 = (oam[8 * i + j] | oam[8 * i + j + 1] << 8 for j in (0, 2, 4))
                if a0 & 0x300 != 0x200 and 0x150 <= (a2 & 0x3FF) < 0x190:
                    fx.append(("%X" % (a2 & 0x3FF), a1 & 0x1FF, a0 & 0xFF, a2 >> 12))
            rows.append({"f": f, "k": k, "y": t.read(F_Y, 16), "prev_y": t.read(PREV_Y, 16), "pose": d[1],
                         "env": env(t), "oam_fx": fx[:8]})
        t.shot(os.path.join(out, "end.png"))
    finally:
        t.close()
    res["rows"] = rows
    with open(os.path.join(out, "splash.json"), "w") as fo:
        json.dump(res, fo, indent=1, default=str)
    print({k: v for k, v in res.items() if k != "rows"})
    prev = None
    for r in rows:
        key = (r["env"][0][0], r["env"][1][0], r["env"][0][2], r["env"][1][2], len(r["oam_fx"]))
        if key != prev or r["f"] % 20 == 0:
            print(r["f"], r["k"], "y", r["y"], "prev", r["prev_y"], "pose", r["pose"], "env", r["env"], "oam", r["oam_fx"])
            prev = key


if __name__ == "__main__":
    main()
