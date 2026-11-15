#!/usr/bin/env python3
"""samus-castle spike: Fusion's ledge grab on Aria's terrain (m5 section 33).

The lead, 2026-11-15: "Yatsustsuna check in Corridor didn't allow a Samus ledge grab". Fusion grabs a ledge from
SamusCheckCollisions: holding the direction she faces, with her y velocity not rising, it wants

  * the clip 8 px **below** her feet, at her own x, to be exactly AIR;
  * nothing solid 40 px above her feet at her own x;
  * something solid 28 px above her feet at x +- 8 px (SAMUS_LEDGE_GRAB_X_RANGE);
  * nothing solid 32 px above her feet there.

So the ledge's top edge must pass through a 4 px window of her fall, and the thing she grabs must answer with
Fusion's SOLID flag -- which Aria's solid-topped cells (one-way floors) do not.

This drops her past a chosen ledge at several x and from several heights and records her pose every frame
(mf SPOSE_HANGING_ON_LEDGE is 24). The ledges come from the room's own collision layer, read with
tools/spikes/samus-collision/room_map.py.

    python3 tools/spikes/samus-castle/ledge.py [room] [NAME=VALUE ...]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

OUT = os.path.join(L.OUT, "ledge")
ARIA_HP = 0x0201327A
HANG = 24                                   # mf SPOSE_HANGING_ON_LEDGE
# room 00-05, read from its collision layer: a full-block ledge whose top is y 320 and whose left edge is x 96
# (cells 12-21 solid at row 320, air at row 312), and the one-way platform at cells 56-59, row 336.
LEDGES = {
    "00-05 block at x 96, top 320": {"room": (0, 5), "x": (84, 86, 88, 90), "key": "RIGHT", "top": 320,
                                     "from": (330, 336, 342)},
    "00-05 one-way at x 448, top 336": {"room": (0, 5), "x": (436, 440, 444), "key": "RIGHT", "top": 336,
                                        "from": (346, 352, 358)},
    # the pool (effect cells from row 400), fallen into holding a direction: the water's line answers one-way
    # like a ledge and must not be grabbed
    "00-05 pool at x 250": {"room": (0, 5), "x": (240, 250, 260), "key": "RIGHT", "top": 400,
                            "from": (380, 390, 396)},
    # 00-25, the thin vertical room beside the far save room (00-31) and the Graham scene room (00-26): the
    # lead's Yasutsuna room. Its right wall carries three one-way brackets, at rows 208, 256 and 304.
    "00-25 bracket at x 192, top 208": {"room": (0, 25), "x": (180, 184, 188), "key": "RIGHT", "top": 208,
                                        "from": (230, 236, 242)},
    "00-25 bracket at x 192, top 256": {"room": (0, 25), "x": (180, 184, 188), "key": "RIGHT", "top": 256,
                                        "from": (278, 284, 290)},
    "00-25 the left wall's step at x 48, top 192": {"room": (0, 25), "x": (56, 64, 72), "key": "LEFT",
                                                    "top": 192, "from": (182, 188, 194)},
}


def let_go(t):
    """Off any ledge she is hanging from, and back on the ground: a grab leaves her held (STANDING_NOT_IN_CONTROL)
    and the next drop would read as a grab that never happened."""
    for _ in range(6):
        t.keys("DOWN")
        t.run(3)
    t.keys("none")
    t.run(30)
    return t.read(L.SD + 1, 8)


def put(t, x, y):
    for _ in range(3):
        t.write(L.SD + 0x16, 16, int((x + 64) * 4))
        t.write(L.SD + 0x18, 16, int(y * 4))
        t.write(L.SD + 0x1C, 16, 0)
        t.run(1)


def drop(t, x, y, key, frames=36):
    before = let_go(t)
    put(t, x, y)
    t.keys(key)
    rows = []
    for _ in range(frames):
        t.run(1)
        rows.append((round(t.read(L.SD + 0x16, 16) / 4.0 - 64, 2), round(t.read(L.SD + 0x18, 16) / 4.0, 2),
                     t.read(L.SD + 1, 8), t.read(L.SD + 0x20, 8)))
    t.keys("none")
    t.run(4)
    return {"x": x, "from": y, "key": key, "pose before": before,
            "grabbed": before != HANG and any(r[2] == HANG for r in rows),
            "poses": sorted({r[2] for r in rows}), "every 3": rows[::3], "ended": rows[-1]}


def main():
    os.makedirs(OUT, exist_ok=True)
    args = [a for a in sys.argv[1:] if "=" not in a]
    defs = {}
    for a in sys.argv[1:]:
        k, _, v = a.partition("=")
        if "=" in a:
            defs[k] = int(v, 0) if v else 1
    tag = "-".join("%s%s" % (k, v) for k, v in defs.items()) or "plain"
    img, _ = L.build("ledge-" + tag, "samus", defines=defs or None)
    s = L.Sess(img, OUT, tag)
    res = {"defines": defs}
    try:
        if not L.wait_play(s.t, True):
            raise SystemExit("never reached play")
        for name, spec in LEDGES.items():
            if args and args[0] not in name:
                continue
            if not L.goto(s, True, spec["room"][0], spec["room"][1], 120, 300):
                res[name] = {"error": "never reached the room"}
                continue
            s.t.write(ARIA_HP, 16, 900)
            s.t.write(L.SD + 5, 8, 0xFF)
            L.give_kit(s.t)
            s.t.run(10)
            res[name] = [drop(s.t, x, y, spec["key"]) for x in spec["x"] for y in spec["from"]]
            s.shot(name.replace(" ", "-").replace(",", ""))
    finally:
        s.close()
    with open(os.path.join(OUT, "%s.json" % tag), "w") as f:
        json.dump(res, f, indent=1, default=str)
    for name, rows in res.items():
        if name == "defines" or isinstance(rows, dict):
            print(name, rows if isinstance(rows, dict) else "")
            continue
        print("==", name)
        for r in rows:
            print("   x %3d from %3d  grabbed %-5s (before %2d) poses %s ended %s  pulled up %s"
                  % (r["x"], r["from"], r["grabbed"], r["pose before"], r["poses"], r["ended"],
                     r.get("pulled up")))
    print("->", os.path.join(OUT, "%s.json" % tag))


if __name__ == "__main__":
    main()
