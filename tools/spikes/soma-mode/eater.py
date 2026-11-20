#!/usr/bin/env python3
"""soma-mode spike (research only): the Samus Eater pits of Nettori's hall, Samus against Soma (m8-soma-bosses.md
9.4: the pits hold him; round 5, lane E).

The hero checks' image (front end, hero question, both hero units, hero-probe). New as HERO (soma or samus), a hand-over
to Sector 1's save room, then Sector 2 room 22 loaded through door 51 (as soma-boss warps). MODE:
  map    the room's map (soma_walker.Room) and every sprite, to find the pits;
  pit    the body put at PIT=x,y (Fusion units, 64 a block; default on the pillar left of the middle pit), then IN
         (default "none:60": key:frames steps) to get into a pit and be eaten, then KEYS (default
         "A:20,RIGHT+A:40,RIGHT:60") to get out; per frame the place, Fusion's pose and
         velocities, Soma's speeds, HP or energy, and every Samus Eater's pose and place.

Writes build/soma-mode/eater-<HERO>-<TAG>/eater.json (places and counts only).

    HERO=samus MODE=map python3 tools/spikes/soma-mode/eater.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks.soma_life import Play, SAVE_ROOM, F_X, F_Y, SAMUS  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_walker as WK  # noqa: E402

SOMA = 0x03006000
SUB = 0x03000BE0
AREA, ROOM = 0x0300002C, 0x0300002D
EQUIP = 0x03001310               # mf gEquipment (+0 currentEnergy)
EATER = 0x27                     # mf PSPRITE_SAMUS_EATER


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def row(t, f, tag=""):
    s = bytes(t.mem(SOMA, 0x40))
    d = bytes(t.mem(SAMUS, 0x30))
    eat = [(e["i"], e["pose"], e["x"], e["y"], e["st"]) for e in B.sprites(t) if e["id"] == EATER and not e["sec"]]
    return {"f": f, "tag": tag, "room": t.read(ROOM, 8), "sub": s16(t.read(SUB, 16)), "x": t.read(F_X, 16),
            "y": t.read(F_Y, 16), "pose": d[1], "fvx": s16(d[0x1A] | d[0x1B] << 8), "fvy": s16(d[0x1C] | d[0x1D] << 8),
            "on": s[0], "svx": s32(s, 0x0C), "svy": s32(s, 0x10), "g": s[2], "hp": t.read(B.SOMA_HP, 16),
            "en": t.read(EQUIP, 16), "eat": eat, "keys": None}


def main():
    hero = os.environ.get("HERO", "soma")
    mode = os.environ.get("MODE", "map")
    tag = os.environ.get("TAG", mode)
    out = os.path.join(TOOLS, "..", "build", "soma-mode", "eater-%s-%s" % (hero, tag))
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-mode"))
    defs = {d: 1 for d in os.environ.get("DEFINES", "").split(",") if d}
    img, _ = C.build_variant("eater-spike" + ("-" + "-".join(sorted(defs)) if defs else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                             defines=defs or None)
    p = Play(img, out, "tmp-e")
    t = p.t
    res = {"hero": hero, "mode": mode}
    rows = []
    try:
        p.new(soma=hero == "soma")
        p.wait_aria() if hero == "soma" else t.run(200)
        res["exit"] = p.exit_to(SAVE_ROOM)
        res["lit"] = p.fusion_lit()
        res["warp"] = B.warp(t, 2, 51)
        t.run(30)
        res["at"] = row(t, 0, "arrived")
        if mode == "map":
            rm = WK.Room(t)
            with open(os.path.join(out, "map.txt"), "w") as f:
                f.write("room %d/%d %d x %d\n" % (rm.a, rm.r, rm.w, rm.h))
                f.write("\n".join(rm.draw()) + "\n")
                f.write(json.dumps(rm.doors) + "\n")
            res["sprites"] = B.sprites(t)
            t.shot(os.path.join(out, "arrived.png"))
        else:
            px, py = (int(v) for v in os.environ.get("PIT", "400,1279").split(","))
            if hero == "soma":
                t.write(B.SOMA_HP, 16, 9999)
                t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | (4 if os.environ.get("DJ") else 0))
            else:
                t.write(EQUIP, 16, 999)
            t.write(F_X, 16, px)
            t.write(F_Y, 16, py)
            for st in os.environ.get("IN", "none:60").split(","):
                k, n = st.split(":")
                t.keys(k)
                for _ in range(int(n)):
                    t.run(1)
                    r = row(t, len(rows), "in")
                    r["keys"] = k
                    rows.append(r)
            t.keys("none")
            t.shot(os.path.join(out, "sit.png"))
            f0 = len(rows)
            for st in os.environ.get("KEYS", "A:20,RIGHT+A:40,RIGHT:60").split(","):
                k, n = st.split(":")
                t.keys(k)
                for _ in range(int(n)):
                    t.run(1)
                    r = row(t, len(rows), "out")
                    r["keys"] = k
                    rows.append(r)
            t.keys("none")
            t.shot(os.path.join(out, "out.png"))
            res["out_from"] = f0
    finally:
        t.close()
    res["rows"] = rows
    with open(os.path.join(out, "eater.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, default=str)[:3000])
    for r in rows[::4]:
        print(r)


if __name__ == "__main__":
    main()
