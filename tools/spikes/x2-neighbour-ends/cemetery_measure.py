#!/usr/bin/env python3
"""Spike (lane X2, batch 14): what a vanilla walk through each of the Cemetery's two boundary doors leaves, so its ends
(tools/aria_bounds.py cemetery_records) arrive where vanilla does. Cold boot into cem-07-13-left (its provisional
record), no links; walk out through 7-13's left door into 7-10 (vanilla), then back through 7-10's door into 7-13.
At each entry, the first frame in the new room and the first controllable one: the player's screen position, the
camera, the facing bit, the current sector/room bytes (measure.py's WATCH). Numbers only.

    python3 tools/spikes/x2-neighbour-ends/cemetery_measure.py [soma|samus]   # -> build/x2-measure/cemetery-<hero>.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import x_crossings as X  # noqa: E402
import sram_trace as T  # noqa: E402
from measure import WATCH, state  # noqa: E402


def through(t, key):
    """Walk `key` until a door triggers; the first frame in the new room and the first controllable one."""
    room0 = t.read(C.A_ROOM)
    t.keys(key)
    met, _ = t.until(600, C.A_MENU, 8, "==", 3)
    rows, _ = t.frames(200, WATCH, stop=(C.A_MENU, 8, "==", 1))
    more, _ = t.frames(4, WATCH)
    rows += more
    t.keys("none")
    first = next((r for r in rows if r["v"][0] != room0 and r["v"][3] == 4), None)
    ctl = next((r for r in rows if r["v"][0] != room0 and r["v"][1] == 1 and r["v"][2] >> 2 == 0 and r["v"][15]),
               None)
    t.run(20)
    return {"trigger": met, "first": first and state(first["v"]), "control": ctl and state(ctl["v"]),
            "settled": state([t.read(a, b) for a, b in WATCH])}


def main(argv):
    hero = argv[0] if argv else "soma"
    out = os.path.join(projconfig.BUILD, "x2-measure")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    links = X.write_links(os.path.join(out, "links-none.json"), [])
    img, _ = C.build_variant("cem-measure-" + hero, units="all", hero_units=True, cold_boot_arrival="aria:cem-07-13-left",
                             cold_boot_hero=hero, links=links)
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    res = {}
    try:
        t.until(600, C.A_MENU, 8, "==", 1)
        t.run(30)
        res["cold_arrival"] = state([t.read(a, b) for a, b in WATCH])
        res["into_07-10"] = through(t, "LEFT")
        res["into_07-13"] = through(t, "RIGHT")
        t.shot(os.path.join(out, "cemetery-%s.png" % hero))
    finally:
        t.close()
    with open(os.path.join(out, "cemetery-%s.json" % hero), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    for k, v in res.items():
        print(k, json.dumps(v)[:700])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
