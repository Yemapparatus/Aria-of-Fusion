"""Lane PB (m15-playtest-station.md 2): the lead's "Make sure missile blocks are weak to all red souls, I was unable to
break a missile block with Giant Skeleton" (2026-11-22). Soma in Sector 1 room 21 (the soma-reds session: the probe's
hand-over to the save room, the walk to room 21, facing left), each red soul (Aria's equipped byte 1-55) thrown with
UP+B against missile blocks (clip 0x54) laid in the room's clipdata, then put back:

  wall    a two-block wall in the column right before his front edge, at his own two rows (a missile block in a
          passage: the lead's case);
  encase  every cell around him (4 columns ahead, 2 behind, 3 rows over his feet's row and the floor row under them)
          but his body's own: whatever way a soul goes it meets one.

    python3 tools/spikes/m15-playtest-station/reds_missile.py [wall|encase|ring] [first last]

Output build/m15-reds/<geometry>-<first>-<last>.json: per soul, the blocks broken (cells) within 120 frames.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks.soma_life import Play, TO_ROOM21, SAVE_ROOM, ROOM21  # noqa: E402
from emu_checks.soma_souls_red import (record, hold_him, clear_slots, him, clip_addr, pin_phase, SOMA_S, SOMA_MP,  # noqa: E402
                                       CMB, ENEMY, MISSILE_BLOCK)
import projconfig  # noqa: E402

HALF_W = 6                       # his half width in px (soma.c HALF_W = 24 sub-pixels)
FRAMES = int(os.environ.get("M15_FRAMES", "240"))


def cells(geom, hx, hy):
    """The cells (bx, by) to lay, facing left: his front edge at hx - HALF_W, his feet's row (hy - 1) // 16."""
    fr = (hy - 1) // 16
    c_front = (hx - HALF_W) // 16                    # the column his front (left) edge is in
    c_back = (hx + HALF_W - 1) // 16
    if geom == "wall":
        return [(c_front - 1, fr - 1), (c_front - 1, fr)]
    if geom == "ring":                               # one free cell around his body, then a ring of blocks
        l, r, top, bot = c_front - 2, c_back + 2, fr - 4, fr + 1
        return [(bx, by) for bx in range(l, r + 1) for by in range(top, bot + 1)
                if bx in (l, r) or by in (top, bot)]
    out = []
    for bx in range(c_front - 4, c_back + 3):
        for by in range(fr - 3, fr + 2):
            if c_front <= bx <= c_back and by in (fr - 1, fr):
                continue
            out.append((bx, by))
    return out


def main(argv):
    geom = argv[1] if len(argv) > 1 else "wall"
    first, last = (int(argv[2]), int(argv[3])) if len(argv) > 3 else (1, 55)
    out = os.path.join(projconfig.BUILD, "m15-reds")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img = os.environ.get("M15_IMAGE")
    if not img:
        img, _ = C.build_variant("m15-reds", units="all", front_end=True, hero_screen=True, hero_units=True,
                                 test_hooks="hero-probe", **C.base_opts(os.environ.get("M15_BASE") or None))
    p = Play(img, out, "tmp-%s-%d" % (geom, first))
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        record(p, 5, 80)
        p.exit_to(SAVE_ROOM)
        p.fusion_lit()
        p.keys(TO_ROOM21)
        assert t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1
        pin_phase(t)
        for _ in range(30):
            hold_him(t)
            t.run(1)
        res["him"] = him(t)
        for soul in range(first, last + 1):
            clear_slots(t)
            hx, hy = him(t)                         # (a soul may have moved him: the layout is his own each throw)
            lay = cells(geom, hx, hy)
            before = {xy: t.read(clip_addr(t, *xy), 16) for xy in lay}
            for xy in lay:
                t.write(clip_addr(t, *xy), 16, MISSILE_BLOCK)
            t.write(CMB + 5, 8, soul)
            t.write(SOMA_MP, 16, 500)
            t.write(ENEMY + 0x14, 16, 999)
            for _ in range(4):
                hold_him(t)
                t.run(1)
            t.keys("UP+B")
            broke, first_f = [], None
            for f in range(FRAMES):
                if f == 2:
                    t.keys("none")
                hold_him(t)
                t.write(SOMA_MP, 16, 500)
                t.run(1)
                if f % 4 == 3 or f == FRAMES - 1:
                    gone = [xy for xy in lay if t.read(clip_addr(t, *xy), 16) != MISSILE_BLOCK]
                    if gone and first_f is None:
                        first_f = f
                    broke = gone
            res[soul] = {"broken": [list(xy) for xy in broke], "first": first_f, "thrown": t.read(CMB + 9, 8),
                         "him": [hx, hy]}
            print(soul, len(broke), first_f, flush=True)
            clear_slots(t)
            for xy, v in before.items():
                t.write(clip_addr(t, *xy), 16, v)
            for _ in range(40):
                hold_him(t)
                t.run(1)
    finally:
        t.close()
        with open(os.path.join(out, "%s-%d-%d.json" % (geom, first, last)), "w") as f:
            json.dump(res, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
