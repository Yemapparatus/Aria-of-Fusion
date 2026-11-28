#!/usr/bin/env python3
"""Spike (lane H of batch 17, the coordinating session's question): what can hold Aria's music player 1 in 05-07 at a
priority above Hammer's song 0x1E (50), so that his talk's PlaySong(0x1E) is refused (cvaos StartSong: the player
busy with a header of higher priority)? The ship-garden image (build/test/images/ship-garden, as tools/test_emu.py
builds it), New at the landing for HERO: the landing, its Save, then each action of the hero's list; player 1 read
every frame (its header, the header's priority byte, busy), each start printed with its length in frames.

    python3 tools/spikes/hammer-music/p1_survey.py HERO [OUT_DIR] [--kit] [--souls]
        --kit (Samus): hero_sound's kit first (missiles, bombs, morph ball, screw attack)
        --souls (Soma): then every red soul equipped and cast (UP+B), every blue soul held (R), MP kept full
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import hero_sound as HS  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402

ACTIONS = {
    "soma": [("B", 2, 40), ("UP+B", 2, 90), ("R", 2, 60), ("R", 40, 30), ("DOWN+B", 2, 40), ("A", 2, 50),
             ("A", 30, 30), ("DOWN", 30, 10), ("DOWN+A", 2, 40), ("L", 2, 40), ("L", 30, 30), ("SELECT", 2, 40),
             ("UP+B", 40, 120)],
    "samus": [("B", 2, 40), ("B", 90, 2), ("none", 1, 60), ("R", 2, 10), ("B", 2, 60), ("R", 2, 10), ("A", 2, 60),
              ("A", 30, 40), ("DOWN", 2, 10), ("DOWN", 2, 20), ("B", 2, 60), ("UP", 2, 30), ("L", 2, 40),
              ("RIGHT+A", 40, 60)],
}


PB, MP = 0x0201325C, 0x0201327C          # Aria's player block (gomode_save ARIA_PLAYER), currentMP


def p1(t, tb):
    info = tb.a_info[1]
    hdr, st = t.read(info), t.read(info + 4)
    busy = bool(st & 0xFFFF) and not st >> 31
    src = t.read(HS.SSND + 0x20 + 4 * 1) if HS.SSND + 0x40 <= hdr < HS.SSND + 0xC0 else 0
    name = ("fusion %s" % tb.f_hdr.get(src)) if src else ("aria %s" % tb.aria_id(hdr))
    return name, t.read(hdr + 2, 8) if hdr else None, busy


def main(argv):
    hero = argv[0]
    C.set_out(argv[1] if len(argv) > 1 and not argv[1].startswith("--") else os.path.join("build", "h-music", "survey"))
    tb = HS.Tables()
    R = G.Run("p1-survey-" + hero, hero)
    t = R.start()
    starts, prev, cur = [], None, "landing"

    def step(n, keys="none"):
        nonlocal prev
        for _ in range(n):
            t.keys(keys)
            R.p.run(1)
            x = p1(t, tb)
            if x[2] and (prev is None or not prev[2] or prev[0] != x[0]):
                starts.append({"at": cur, "f": t.frame(), "sound": x[0], "prio": x[1], "frames": 0})
            if x[2] and starts and starts[-1]["sound"] == x[0]:
                starts[-1]["frames"] += 1
            prev = x
        t.keys("none")

    try:
        for _ in range(500):
            step(1)
            if t.read(G.LANDING, 8) == 2:
                break
        cur = "save"
        R.answer("save")
        step(120)
        cur = "right"
        step(30, "RIGHT")                       # out from under the hatch (the beam would take him)
        step(20)
        if hero == "samus" and "--kit" in argv:
            for i, v in enumerate(HS.KIT):      # hero_sound's kit: missiles, bombs, morph ball, screw attack
                t.write(HS.SB + (HS.F_EQUIP - 0x03000000) + i, 8, v)
        for k, hold, after in ACTIONS[hero]:
            cur = "%s x%d" % (k, hold)
            step(hold, k)
            step(after)
        if hero == "soma" and "--souls" in argv:
            for kind, off, n, keys, hold in (("red", 0xC0, 56, "UP+B", 2), ("blue", 0xF8, 26, "R", 60)):
                for i in range(n):
                    b = i + 1 if kind == "red" else i
                    if kind == "blue" and i == 0:
                        continue
                    a = PB + off + (b - 1) // 2
                    t.write(a, 8, t.read(a, 8) | (0x10 if (b - 1) & 1 else 0x01))
                    t.write(PB + (0x0D if kind == "red" else 0x0E), 8, b)
                    t.write(MP, 16, 999)
                    cur = "%s %d" % (kind, i)
                    step(hold, keys)
                    step(100)
                    t.write(0x0201327A, 16, t.read(0x0201327E, 16))     # his HP to its maximum
    finally:
        t.close()
    for s in starts:
        print(json.dumps(s))


if __name__ == "__main__":
    main(sys.argv[1:])
