#!/usr/bin/env python3
"""hero-sound spike: which voice Aria gives Soma's swing. Vanilla-behaviour Aria (no hero units), 03-23, B twelve
times 40 frames apart; prints the song ids that start on players 2 and 6 after each press.

    python3 tools/spikes/hero-sound/soma_swing_voices.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks import hero_sound as HS  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    out = os.path.join(projconfig.BUILD, "hero-sound", "swing-voices")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    tb = HS.Tables()
    img, info = C.build_variant("snd-ref-aria-0323", units="all", cold_boot_arrival="aria:dance-hall-03-23")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, marks = [], {}
    try:
        t.cmd("reset")
        AS.wait_control(t, 900)
        t.run(10)
        steps = []
        for i in range(12):
            steps += [("B", 4, "b%d" % i), ("none", 36 + i)]
        HS.play(t, steps, lambda t: HS.aria_row(t, tb), rows, marks)
    finally:
        t.close()
    ev = HS.aria_starts(rows, tb)
    for i in range(12):
        print(i, [(e["id"], e["slot"], e["f"] - marks["b%d" % i], e["len"]) for e in HS.after(ev, marks["b%d" % i], 30)])


if __name__ == "__main__":
    main()
