#!/usr/bin/env python3
"""soma-menu spike (research only; round 5, the lead's note of 2026-11-20: "Is rune ring working? IT didn't seem to
grant increased MP regeneration speed"). Aria's MP regeneration measured with Soma in the castle, without and with
the Rune Ring (accessory byte 0x29, Aria's armour list; its owned count at player block +0xAC + 0x29 - 0x19).

The soma-combat lab's image (New as Soma, a hand-over to castle arrival 0x8001). For each trial his MP is set to 0
(maximum MAXMP) and he stands for FRAMES frames; per frame his MP (player block +0x20). The first trial also logs
every CPU store to the MP halfword with its PC (the tracer's watch), which names Aria's regeneration routine.

  none     no accessory (+0x11 0xFF)
  byte     the Rune Ring's byte written into +0x11 (owned), nothing else
  menu     the Rune Ring equipped through Aria's own menu (START, DOWN, A, DOWN DOWN to ACCESSORY, A, the ring's list
           entry, A, B, B), so that Aria's equip routine runs

Writes build/soma-menu/rune-ring/result.json and prints MP gained per trial and the frames between gains.

    python3 tools/spikes/soma-menu/rune_ring.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "soma-menu", "rune-ring"))
PB = L.ARIA_PLAYER
RUNE = 0x29
FRAMES = int(os.environ.get("FRAMES", "400"))
MAXMP = int(os.environ.get("MAXMP", "200"))


def gains(series):
    at = [i for i in range(1, len(series)) if series[i] > series[i - 1]]
    return {"gained": series[-1] - series[0], "first": at[:3], "gaps": sorted({b - a for a, b in zip(at, at[1:])}),
            "per_gain": sorted({series[i] - series[i - 1] for i in at})}


def main():
    os.makedirs(OUT, exist_ok=True)
    lab = L.Lab("rune-ring", None, variant="lab-spear")
    t = lab.t
    res = {}
    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 0))
        t.write(PB + 0x24, 16, MAXMP)

        def trial(name, watch=False):
            t.write(PB + 0x20, 16, 0)
            t.run(1)
            path = os.path.join(OUT, "watch-%s.txt" % name)
            if watch:
                t.cmd("watch %d %d %s" % (PB + 0x20, PB + 0x22, path))
            rows, _ = t.frames(FRAMES, ((PB + 0x20, 16), (PB + 0x11, 8)))
            if watch:
                t.cmd("watch off")
                with open(path) as f:
                    res[name + "_stores"] = sorted({ln.split()[1] for ln in f if ln.strip()})
            s = [r["v"][0] for r in rows]
            res[name] = dict(gains(s), acc=rows[-1]["v"][1])

        t.write(PB + 0x11, 8, 0xFF)
        trial("none", watch=True)
        t.write(PB + 0xAC + RUNE - 0x19, 8, 1)
        t.write(PB + 0x11, 8, RUNE)
        trial("byte")
        # through Aria's menu: off first, then equipped by its own EQUIP page
        t.write(PB + 0x11, 8, 0xFF)
        script = [("START", 40), ("DOWN", 8), ("A", 40), ("DOWN", 8), ("DOWN", 8), ("A", 12)]
        for k, n in script:
            t.keys(k)
            t.run(2)
            t.keys("none")
            t.run(n)
        # the accessory list: "---" then what he holds in index order; the ring is the only accessory held
        for k, n in (("RIGHT", 8), ("A", 12), ("B", 40), ("B", 40)):
            t.keys(k)
            t.run(2)
            t.keys("none")
            t.run(n)
        res["menu_acc"] = t.read(PB + 0x11, 8)
        trial("menu")
    finally:
        lab.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
