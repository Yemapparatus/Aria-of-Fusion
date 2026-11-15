#!/usr/bin/env python3
"""samus-castle spike: does Aria's own hero jump up through 00-05's staircase from below, where hers stops?
(waterjump.py found her jumps from the pool stopped by the stairs' underside: feet at y 364 at x 157, 332 further
right.) Soma, New as SOMA in the demo image, Aria's room request into 00-05's pool, then a jump (A held) at each x;
recorded: the highest his feet reach, and whether he is then above the stair line her head met.
    python3 tools/spikes/samus-castle/stairs_below.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_water as SW  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-castle", "stairs-below")
P0, CAM_X, CAM_Y = 0x020004E4, 0x0200A09A, 0x0200A09E


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    opts = dict(C.base_opts("mars-demo"))
    opts.update(W.starts())
    img, _ = C.build_variant("waterjump-demo-mars-demo", units="all", front_end=True, hero_screen=True,
                             hero_units=True, links=W.LINKS, **opts)
    P = []
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=58)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        p.run(120)
        from emu_checks.crossing_progress import aria_room_request
        aria_room_request(t, 0, 5, 200, 370)          # onto the one-way platform (her standing y there: 383.75)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        p.run(60)

        def x():
            return s16(t.read(P0 + 0x42, 16)) + t.read(CAM_X, 16)

        def y():
            return s16(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16)
        for want in (186, 195, 205):
            SW.clear_enemies(t)
            for _ in range(300):
                d = want - x()
                if abs(d) < 2:
                    break
                t.keys("RIGHT" if d > 0 else "LEFT")
                t.run(1)
            t.keys("none")
            t.run(60)
            x0, y0 = x(), y()
            ys = []
            t.keys("A")
            for f in range(70):
                if f == 30:
                    t.keys("none")
                t.run(1)
                ys.append(y())
            print("Soma x %d from y %d: highest feet y %d (rose %d); her feet stopped at 364 (x 157) and 332 (x 175+)"
                  % (x0, y0, min(ys), y0 - min(ys)))
            t.pixels(os.path.join(OUT, "soma-x%d.png" % x0))
            t.run(40)
    finally:
        t.close()


if __name__ == "__main__":
    main()
