#!/usr/bin/env python3
"""title-screen spike: the built screen as the emulator draws it -- the title with PRESS START on and off, then the
files and each choice -- kept as PNGs under build/title-screen/shots/ (1:1 and three times larger).

    python3 tools/spikes/title-screen/shots.py [IMAGE]     default: build/demo/aria-of-fusion-demo.gba
Runs in the save-chip tracer (the screen runs from work RAM, which the plain runner reports as a crash).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import frontend_common as F  # noqa: E402
import sram_trace as T  # noqa: E402
import title_art as TA  # noqa: E402

OUT = os.path.join(ROOT, "build", "title-screen", "shots")


def keep(t, name):
    w, h, rgb = t.pixels()
    rows = [[tuple(rgb[(y * w + x) * 3:(y * w + x) * 3 + 3]) for x in range(w)] for y in range(h)]
    TA.write_png(os.path.join(OUT, name + ".png"), rows)
    TA.write_png(os.path.join(OUT, name + "-x3.png"), rows, 3)
    return rows


def main():
    img = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "demo", "aria-of-fusion-demo.gba")
    os.makedirs(OUT, exist_ok=True)
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=55)
    try:
        t.sram_load(b"\x00" * T.SRAM_SIZE)
        t.cmd("reset")
        print("screen up after", F.wait_screen(t, 200, title=True), "frames;", F.state(t)["level"])
        t.run(5)
        keep(t, "1-title-on")
        print("box on", t.read(F.KFRONT_RAM + 0x2D, 8), "dispcnt 0x%04X" % t.read(F.DISPCNT, 16))
        for _ in range(64):
            t.run(1)
            if not t.read(F.KFRONT_RAM + 0x2D, 8):
                break
        t.run(1)
        keep(t, "2-title-off")
        print("box off at frame", F.state(t)["frames"])
        F.key(t, "START")
        t.run(4)
        print("after START:", F.state(t)["level"], "dispcnt 0x%04X" % t.read(F.DISPCNT, 16))
        keep(t, "3-files")
        F.key(t, "A")
        t.run(4)
        keep(t, "4-actions")
        print(F.screen(t)[0][12:18])
        F.key(t, "B")
        t.run(2)
        F.key(t, "B")
        t.run(4)
        print("after B, B:", F.state(t)["level"])
        keep(t, "5-title-again")
    finally:
        t.close()


if __name__ == "__main__":
    main()
