#!/usr/bin/env python3
"""soma-mode spike (research only): a vertical room change on the station, Samus against Soma (the lead, 2026-11-19:
"Soma's position seems to reset when going through vertical room transitions, this is making it hard to make some
jumps"; docs/design/m8-soma-engine-r4.md 4).

The hero checks' image (front end, hero question, both hero units, hero-probe). New as HERO (soma or samus), a hand-over
to Sector 1's save room (arrival 3), soma-life's walk into room 21, then LEFT until he drops through the pit at its
foot (door 110, a NO_HATCH door, x blocks 10-11, row 41) into room 51; per frame the room, the sub-mode, the body's
place, its velocities (Fusion's and Soma's own), grounded. Then, once landed in room 51, JUMP=keys (default "A" held
40 frames, "RIGHT+A" etc.) to try to go back up through door 111 (x blocks 25-26, row 2). POKE=1 instead puts the body
under door 111 in mid-air with a jump's speed (Soma: struct SomaState +0x10; Samus: her yVelocity), so the two can be
compared at the same place.

Writes build/soma-mode/vdoor-<HERO>-<TAG>/vdoor.json (places and counts only).

    HERO=soma python3 tools/spikes/soma-mode/vdoor.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks.soma_life import Play, SAVE_ROOM, TO_ROOM21, F_X, F_Y, SAMUS  # noqa: E402

SOMA = 0x03006000
SUB = 0x03000BE0
AREA, ROOM = 0x0300002C, 0x0300002D
CLIP = (0x0300009C, 0x030000A0)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def row(t, f, tag):
    s = bytes(t.mem(SOMA, 0x40))
    d = bytes(t.mem(SAMUS, 0x30))
    return {"f": f, "tag": tag, "room": t.read(ROOM, 8), "sub": s16(t.read(SUB, 16)), "x": t.read(F_X, 16),
            "y": t.read(F_Y, 16), "pose": d[1], "fvx": s16(d[0x1A] | d[0x1B] << 8), "fvy": s16(d[0x1C] | d[0x1D] << 8),
            "on": s[0], "svx": s32(s, 0x0C), "svy": s32(s, 0x10), "g": s[2], "stand": d[0x20]}


def column(t, bx, by0, by1):
    base, w = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
    return [t.read(base + 2 * (by * w + bx), 16) for by in range(by0, by1)]


def main():
    hero = os.environ.get("HERO", "soma")
    tag = os.environ.get("TAG", "walk")
    out = os.path.join(TOOLS, "..", "build", "soma-mode", "vdoor-%s-%s" % (hero, tag))
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-mode"))
    img, _ = C.build_variant("vdoor-spike", units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe")
    p = Play(img, out, "tmp-v")
    t = p.t
    rows = []
    res = {"hero": hero}
    try:
        p.new(soma=hero == "soma")
        p.wait_aria() if hero == "soma" else t.run(200)
        res["exit"] = p.exit_to(SAVE_ROOM)
        res["lit"] = p.fusion_lit()
        p.keys(TO_ROOM21)
        res["at21"] = row(t, 0, "at21")
        res["cols21"] = {bx: column(t, bx, 34, 43) for bx in range(7, 15)}
        base, w = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
        for bx in (10, 11):                     # the pit's cover (clip 0x50/0x51, 0x60/0x61) opened in RAM; 0x28 below is the transition
            for by in (39, 40):
                t.write(base + 2 * (by * w + bx), 16, 0)
        print("at21", res["at21"])
        for bx, c in res["cols21"].items():
            print("col", bx, ["%04X" % v for v in c])
        t.keys("LEFT")
        f = 0
        for f in range(1, 400):
            t.run(1)
            if t.read(F_X, 16) <= 740:
                t.keys("none")          # over the pit: let go, so that no ledge is caught
            r = row(t, f, "drop")
            rows.append(r)
            if r["room"] == 51 and r["sub"] == 2 and (r["g"] if hero == "soma" else r["stand"] == 0):
                break
        t.keys("none")
        t.run(20)
        res["landed51"] = row(t, f, "landed")
        res["col25"] = column(t, 25, 0, 14)
        res["col26"] = column(t, 26, 0, 14)
        if os.environ.get("POKE") == "1":
            x, y = 26 * 64, int(os.environ.get("PY", str(4 * 64 + 40)))
            t.write(F_X, 16, x)
            t.write(F_Y, 16, y)
            t.run(1)
            if hero == "soma":
                t.write(SOMA + 0x10, 32, (-(0x4F400 >> 6)) & 0xFFFFFFFF)
                t.write(SOMA + 2, 8, 0)
            else:
                t.write(SAMUS + 1, 8, 4)                    # SPOSE_MID_AIR
                t.write(SAMUS + 0x1C, 16, int(os.environ.get("SVY", "40")) & 0xFFFF)
                t.write(SAMUS + 0x20, 8, 2)
            seq = [("none", 120)]
        else:
            seq = [(k.split(":")[0], int(k.split(":")[1])) for k in os.environ.get("JUMP", "A:40,none:80").split(",")]
        g = 0
        for k, n in seq:
            t.keys(k)
            for _ in range(n):
                t.run(1)
                g += 1
                rows.append(row(t, g, "up-" + k))
        t.keys("none")
        t.shot(os.path.join(out, "end.png"))
    finally:
        t.close()
    res["rows"] = rows
    with open(os.path.join(out, "vdoor.json"), "w") as fo:
        json.dump(res, fo, indent=0)
    print({k: v for k, v in res.items() if k != "rows"})
    last = None
    for r in rows:
        key = (r["room"], r["sub"])
        if key != last or r["f"] % 5 == 0:
            print(r)
        last = key


if __name__ == "__main__":
    main()
