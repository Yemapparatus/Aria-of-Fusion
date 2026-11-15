#!/usr/bin/env python3
"""samus-castle spike: her jump from 00-05's water, cut short near the one-way platform's left edge
(m5-samus-water.md 4: "within about 10 px of the left edge ... stops her under it, 20 px up instead of 58").

The water check's own route (the demo image, New as SAMUS, Gravity Suit off, Aria's room request into the pool),
then for each start x: walk on the water line to it, settle, jump (A held 30 frames) and record the highest point,
where it stopped and the cells over her head as the bridge answers them.
    python3 tools/spikes/samus-castle/waterjump.py [x,x,...]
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

OUT = os.path.join(ROOT, "build", "samus-castle", "waterjump")


def main():
    xs = [float(v) for v in sys.argv[1].split(",")] if len(sys.argv) > 1 and sys.argv[1] != "-v" else [160, 175, 182, 188, 194, 200, 215]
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
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "New")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator -> 00-04")
        t.write(SW.EQ + 0x0C, 8, t.read(SW.EQ + 0x0C, 8) & ~0x20)
        SW.to_pool(p, t, True)

        def x():
            return t.read(SW.SD + 0x16, 16) / 4.0 - 64

        def y():
            return t.read(SW.SD + 0x18, 16) / 4.0
        SW.clear_enemies(t)
        t.keys("LEFT")
        t.run(45)
        t.keys("none")
        t.run(90)
        for want in xs:
            SW.clear_enemies(t)
            for _ in range(200):
                d = want - x()
                if abs(d) < 1.5:
                    break
                t.keys("RIGHT" if d > 0 else "LEFT")
                t.run(1)
            t.keys("none")
            t.run(40)
            x0, y0 = x(), y()
            t.keys("A")
            ys, trace = [], []
            for f in range(90):
                if f == 30:
                    t.keys("none")
                t.run(1)
                ys.append(y())
                trace.append("%d:%.1f/p%d" % (f, y(), t.read(SW.SD + 1, 8)))
                if len(ys) > 1 and ys[-1] == ys[-2] and not any(k.startswith("shot") for k in trace):
                    t.pixels(os.path.join(OUT, "apex-x%d.png" % int(x0)))
                    trace.append("shot")
            top = min(ys)
            print("x %6.2f from y %6.2f: rose %5.2f px (highest y %6.2f at frame %d)" % (x0, y0, y0 - top, top,
                                                                                       ys.index(top)))
            if "-v" in sys.argv:
                print("   ", " ".join(trace[:40]))
            t.run(30)
    finally:
        t.close()


if __name__ == "__main__":
    main()
