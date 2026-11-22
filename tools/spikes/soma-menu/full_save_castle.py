#!/usr/bin/env python3
"""soma-menu spike (research only; round 6's third batch, lane P: the lead, 2026-11-21, of the 100% go-mode save: "I
didn't see those items in that save"). The castle half of the question: tools/gomode_save.py's session M up to the full
save (New as SOMA at 00-00, the seed's things and 2a written into Aria's player block), then Aria's own menu: START,
EQUIP, each slot's list scrolled to its end, a picture of every page, so that what Aria's menu shows of the nine is
seen.

    python3 tools/spikes/soma-menu/full_save_castle.py [IMAGE]

Writes build/soma-menu/full-save-castle/ (pictures, result.json).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import gomode_save as G  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402

ROOT = projconfig.ROOT
OUT = os.path.join(ROOT, "build", "soma-menu", "full-save-castle")
PB = G.ARIA_PLAYER


def press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def main(argv):
    img = os.path.abspath(argv[0] if argv else os.path.join(ROOT, "build", "samus-mode", "aria-of-fusion-samus-mode.gba"))
    os.makedirs(OUT, exist_ok=True)
    P, r = [], {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=150)
    p = AP.Play(t, P)
    try:
        G.soma_new(t, p, P)
        G.give_full(t)
        t.run(30)
        r["held"] = {"weapons": sum(1 for i in range(59) if t.read(PB + 0x58 + i, 8)),
                     "armour": sum(1 for i in range(45) if t.read(PB + 0x93 + i, 8))}
        t.shot(os.path.join(OUT, "play.png"))
        press(t, "START", 40)
        press(t, "DOWN", 8)
        press(t, "A", 40)
        t.shot(os.path.join(OUT, "equip.png"))
        for k, name in enumerate(("hand", "body", "accessory")):
            if k:
                press(t, "DOWN", 8)
            press(t, "A", 20)
            t.shot(os.path.join(OUT, "%s-00.png" % name))
            for j in range(1, 9):
                for _ in range(4):
                    press(t, "DOWN", 6)
                t.shot(os.path.join(OUT, "%s-%02d.png" % (name, j)))
            press(t, "B", 20)
        press(t, "B", 40)
        press(t, "B", 60)
    finally:
        t.close()
    r["problems_play"] = P
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
