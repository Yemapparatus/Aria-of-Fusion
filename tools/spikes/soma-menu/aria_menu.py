#!/usr/bin/env python3
"""soma-menu spike (research only): Aria's own pause menu as the player sees it, for his Aria-style menu on the station
(the lead, 2026-11-19: "as similar to the Aria menu as possible"; docs/design/m9-soma-menu.md). The soma-combat lab's
image: New as Soma, a hand-over to a castle room (ARRIVAL, default 0x8001), souls given (SOULS: "red,blue,yellow"
lists of Aria's soul bytes; default a few of each), then a key script; a screenshot after each step under
build/soma-combat/aria-menu/.

    python3 tools/spikes/soma-menu/aria_menu.py ["name:KEYS:frames,..."]

KEYS "none" or keys joined with "+"; each key is pressed for 2 frames, then nothing for the rest of the frames.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

PB = L.ARIA_PLAYER
DEFAULT = "open:START:90,down:DOWN:20,a:A:60,a2:A:60,down2:DOWN:20,b:B:40,b2:B:40,close:START:60"


def main():
    script = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    arrival = int(os.environ.get("ARRIVAL", "0x8001"), 0)
    lab = L.Lab("aria-menu", None, variant="lab-spear")
    t = lab.t
    try:
        lab.new_soma()
        lab.aria_goto(arrival)
        reds = [int(v, 0) for v in os.environ.get("RED", "1,5,38,12").split(",")]
        blues = [int(v, 0) for v in os.environ.get("BLUE", "2,3,4").split(",")]
        yellows = [int(v, 0) for v in os.environ.get("YELLOW", "0,1,3").split(",")]
        for r in reds:
            t.write(PB + 0xC0 + r - 1, 8, 1)
        for b in blues:
            t.write(PB + 0xF8 + b // 2, 8, t.read(PB + 0xF8 + b // 2, 8) | (1 << (4 * (b & 1))))
        for y in yellows:
            t.write(PB + 0x112 + y // 2, 8, t.read(PB + 0x112 + y // 2, 8) | (1 << (4 * (y & 1))))
        t.run(30)
        for i, step in enumerate(script.split(",")):
            name, k, n = step.split(":")
            if k != "none":
                t.keys(k)
                t.run(2)
            t.keys("none")
            t.run(int(n))
            t.shot(os.path.join(lab.out, "%02d-%s.png" % (i, name)))
    finally:
        lab.close()
    print("shots in", lab.out)


if __name__ == "__main__":
    main()
