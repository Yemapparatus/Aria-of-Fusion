#!/usr/bin/env python3
"""soma-mode spike (research only): the station's ladders as Fusion runs them for Samus, the measure for Soma's
climbing (docs/design/m8-soma-mode.md 28; the lead: "Ladders: Allow Soma to climb"). The soma-life image (hero units,
the hero-probe), New as SAMUS (HERO=soma: New as SOMA, the same steps for comparison), a hand-over to the Main Deck's
docking hall (0/3, arrival 0x0002). Rung clipdata is put in the room's clipdata in RAM, as the gate checks put blocks:

  W  a wall ladder: cells (15, 4..10) = 0x19 (RIGHT_WALL_RUNGS, solid) and the hall's ceiling above it opened
     (cells (14..17, 1..4) but the pillar's made air, so that there is room to stand on top), the hero teleported to x 16.5 blocks on the
     floor beside it, facing left; A (a straight jump), then LEFT held while she falls; per frame pose, x, y; then UP held 90 frames (the climb and the pull-up).
  D  the same pillar, grabbed again, then DOWN held (the climb down and the letting go at its foot).
  C  a ceiling ladder: cells (13..19, 6) = 0x18 (CEILING_RUNGS, solid); under it, A with UP held; RIGHT held 90
     frames, then A (letting go).

Writes build/soma-mode/ladder/<hero>.json: per phase the frames (pose, x, y in Fusion sub-pixels). No ROM bytes.

    python3 tools/spikes/soma-mode/ladder.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_life as SL  # noqa: E402

HALL = 0x0002
CLIP = (0x0300009C, 0x030000A0)
WALL_RUNGS, CEIL_RUNGS = 0x19, 0x18
HERO = os.environ.get("HERO", "samus")
OUT = os.path.join(TOOLS, "..", "build", "soma-mode", "ladder")


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def row(t):
    return (t.read(SL.POSE, 8), t.read(SL.F_X, 16), t.read(SL.F_Y, 16))


def hold(t, keys, n, rec):
    t.keys(keys)
    for _ in range(n):
        t.run(1)
        rec.append(row(t))
    t.keys("none")


def put(t, cells, v):
    for cx, cy in cells:
        t.write(clip_addr(t, cx, cy), 16, v)


def main():
    os.makedirs(OUT, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-mode", "ladder", "run"))
    img, _ = C.build_variant("soma-ladder-spike", units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe")
    p = SL.Play(img, OUT, "tmp-" + HERO)
    t = p.t
    res = {"hero": HERO}
    try:
        p.new(soma=HERO == "soma")
        p.fusion_lit()
        aid = p.exit_to(HALL)
        res["arrival"] = aid
        p.fusion_lit()
        t.run(30)
        res["start"] = row(t)
        floor_y = 11 * 64 - 1                 # the floor of row 11 (the hall's floor from x 13 on)
        pillar = [(15, y) for y in range(4, 11)]
        roof = [(x, y) for x in range(14, 18) for y in range(1, 5) if (x, y) != (15, 4)]   # opened: room above it
        ceiling = [(x, 6) for x in range(13, 20)]
        res["cells_before"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in pillar + ceiling]

        def place(xpx):
            t.write(SL.F_X, 16, xpx * 4)
            t.write(SL.F_Y, 16, floor_y)
            t.run(10)
            hold(t, "LEFT", 1, [])
            t.run(20)

        for tag in ("W", "D"):
            put(t, roof, 0)
            put(t, pillar, WALL_RUNGS)
            place(16 * 16 + 9)
            rec = []
            hold(t, "A", 22, rec)
            hold(t, "LEFT", 40, rec)
            hold(t, "UP" if tag == "W" else "DOWN", 90, rec)
            t.run(30)
            rec.append(row(t))
            t.shot(os.path.join(OUT, "%s-%s.png" % (HERO, tag)))
            res[tag] = rec
            put(t, pillar, 0)
        put(t, ceiling, CEIL_RUNGS)
        place(16 * 16 + 8)
        rec = []
        hold(t, "A+UP", 40, rec)
        hold(t, "UP", 20, rec)
        t.shot(os.path.join(OUT, "%s-C-hang.png" % HERO))
        hold(t, "RIGHT", 90, rec)
        hold(t, "none", 10, rec)
        hold(t, "A", 3, rec)
        hold(t, "none", 40, rec)
        res["C"] = rec
        put(t, ceiling, 0)
    finally:
        t.close()
    with open(os.path.join(OUT, HERO + ".json"), "w") as f:
        json.dump(res, f)
    for k in ("W", "D", "C"):
        r = res.get(k) or []
        print(k, " ".join("%d:%x/%d,%d" % (i, a, b / 4, c / 4) for i, (a, b, c) in enumerate(r)))


if __name__ == "__main__":
    main()
