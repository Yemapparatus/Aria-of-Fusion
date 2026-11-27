#!/usr/bin/env python3
"""Spike (lane S of batch 16): 05-07 as the full-size ship would use it. The ship-garden image (tools/emu_checks/
ship_garden.py), New at the landing for HERO, Stay; then:
  - Aria's OBJ slot table (0x02012FF0, 16 entries: in use or not), DISPCNT, BG0-3 control (priority, char and map
    bases), the scroll registers' shadow, while the hero walks to the left end and back to the right end (the camera);
  - the most OAM entries shown (not hidden) in any frame, sampled every 2 frames while walking, attacking and jumping;
  - screenshots: the room as it stands (ship-room-HERO.png), and at each end.
Numbers and screenshots only, under build/ship-full/.

    python3 tools/spikes/ship-full/room_probe.py [soma|samus]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import ship_garden as SG  # noqa: E402

PX, PY = 0x02000526, 0x0200052A


def shown(t):
    """(entries shown, the last index of one below the ship's first (98), entries in 98-127 that are not the ship's)."""
    raw = t.mem(0x07000000, 1024)
    n, last, foreign = 0, -1, 0
    for i in range(128):
        a0 = raw[8 * i] | raw[8 * i + 1] << 8
        a1 = raw[8 * i + 2] | raw[8 * i + 3] << 8
        a2 = raw[8 * i + 4] | raw[8 * i + 5] << 8
        if (a0 >> 8) & 3 == 2 or (a0 == 0 and a1 == 0x1E0):
            continue
        n += 1
        if i < 98:
            last = i
        elif (a2 >> 12) not in (12, 13) or not 0x200 <= (a2 & 0x3FF) < 0x380:
            foreign += 1
    return n, last, foreign


def state(t):
    return {"px": SG.sx(t.read(PX, 16)), "py": SG.sx(t.read(PY, 16)),
            "bghofs_shadow": [t.read(0x03002C80 + 4 * k, 16) for k in range(4)],
            "slots": [t.read(0x02012FF0 + 8 * i, 8) & 1 for i in range(17)]}


def main(argv):
    hero = argv[0] if argv else "soma"
    out = os.path.join(projconfig.BUILD, "ship-full")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    R = SG.Run("room-probe-" + hero, hero)
    t = R.start()
    res = {"hero": hero}
    try:
        R.landing()
        R.answer("stay")
        R.p.run(60)
        t.shot(os.path.join(out, "ship-room-%s.png" % hero))
        res["dispcnt"] = hex(t.read(0x04000000, 16))
        res["bgcnt"] = [hex(t.read(0x04000008 + 2 * k, 16)) for k in range(4)]
        res["bldcnt"] = hex(t.read(0x04000050, 16))
        res["stand"] = state(t)
        most, last_most, ends, foreign = 0, -1, {}, 0
        for k, frames in (("LEFT", 150), ("RIGHT", 220)):
            t.keys(k)
            for i in range(frames):
                t.run(1)
                if i % 2 == 0:
                    n, last, fo = shown(t)
                    most, last_most, foreign = max(most, n), max(last_most, last), max(foreign, fo)
            t.keys("none")
            t.run(10)
            ends[k] = state(t)
            t.shot(os.path.join(out, "ship-room-%s-%s.png" % (hero, k.lower())))
        for i in range(int(os.environ.get("BUSY", "120"))):
            t.keys(("B", "none", "A", "none", "DOWN+B", "none", "UP+B", "none", "RIGHT+B", "LEFT+B")[(i // 6) % 10])
            t.run(2)
            n, last, fo = shown(t)
            most, last_most, foreign = max(most, n), max(last_most, last), max(foreign, fo)
        t.keys("none")
        res["ends"] = ends
        res["oam_most_shown"], res["oam_last_index_below_98"], res["foreign_in_98_127"] = most, last_most, foreign
        res["after"] = state(t)
    finally:
        t.close()
    with open(os.path.join(out, "room-%s.json" % hero), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv[1:])
