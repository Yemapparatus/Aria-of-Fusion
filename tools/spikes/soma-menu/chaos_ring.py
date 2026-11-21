#!/usr/bin/env python3
"""soma-menu spike (research only; round 6's third batch, lane P: the lead, 2026-11-21, "Add the Hard Mode and Boss
Rush items and Chaos Ring to the 100% file and to the rando pool"). Aria's Chaos Ring (accessory byte 0x2C, Aria's
armour list 44; its owned count at player block +0xAC + 0x2C - 0x19) measured with Soma in the castle, as
rune_ring.py measured the Rune Ring.

The soma-combat lab's image (New as Soma, a hand-over to castle arrival 0x8001). His maximum MP is set to MAXMP. Trials,
each FRAMES frames of his MP (player block +0x20) a frame:

  none     no accessory (+0xFF): MP 0, then the regeneration (1 every 64 frames)
  ring     the Chaos Ring's byte written into +0x11 (owned): MP 0; the tracer's watch on the MP halfword logs every
           CPU store with its PC, which names the writer
  spent    the ring still worn, MP set to 7 in the middle of the run (as a soul's cost would leave it)
  off      the ring taken off (+0x11 0xFF), MP 0: the regeneration again

Writes build/soma-menu/chaos-ring/result.json and prints the per-trial MP rows.

    python3 tools/spikes/soma-menu/chaos_ring.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "soma-menu", "chaos-ring"))
PB = L.ARIA_PLAYER
CHAOS = 0x2C
FRAMES = int(os.environ.get("FRAMES", "40"))
MAXMP = int(os.environ.get("MAXMP", "200"))


def main():
    os.makedirs(OUT, exist_ok=True)
    lab = L.Lab("chaos-ring", None, variant="lab-spear")
    t = lab.t
    res = {"maxmp": MAXMP}
    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 0))
        t.write(PB + 0x24, 16, MAXMP)

        def trial(name, mp0, watch=False, poke=None):
            t.write(PB + 0x20, 16, mp0)
            path = os.path.join(OUT, "watch-%s.txt" % name)
            if watch:
                t.cmd("watch %d %d %s" % (PB + 0x20, PB + 0x22, path))
            rows, _ = t.frames(FRAMES // 2, ((PB + 0x20, 16), (PB + 0x11, 8)))
            if poke is not None:
                t.write(PB + 0x20, 16, poke)
            rows2, _ = t.frames(FRAMES - FRAMES // 2, ((PB + 0x20, 16), (PB + 0x11, 8)))
            if watch:
                t.cmd("watch off")
                with open(path) as f:
                    res[name + "_stores"] = sorted({ln.split()[1] for ln in f if ln.strip()})
            res[name] = {"mp": [r["v"][0] for r in rows + rows2], "acc": rows[-1]["v"][1]}

        t.write(PB + 0x11, 8, 0xFF)
        trial("none", 0)
        t.write(PB + 0xAC + CHAOS - 0x19, 8, 1)
        t.write(PB + 0x11, 8, CHAOS)
        trial("ring", 0, watch=True)
        trial("spent", MAXMP, poke=7)
        t.write(PB + 0x11, 8, 0xFF)
        trial("off", 0)
    finally:
        lab.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
