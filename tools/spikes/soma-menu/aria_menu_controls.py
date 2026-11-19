#!/usr/bin/env python3
"""soma-menu spike (research only): the pause menu's controls, measured key by key for the survey
(build/soma-menu/aria-menu-survey.md section 7). The soma-combat lab's image as aria_menu_probe.py (New as Soma, a
castle room, an inventory written into Aria's player block, HP lowered to 100 so that a Potion can be used), then a
fixed key script; per frame: the menu state, the cursors, the player block's equipped bytes, HP, the first item count,
the ability switches, the sound-effect player's song (gMPlayInfo_5) and the music player's song and status
(gMPlayInfo_0).

    python3 tools/spikes/soma-menu/aria_menu_controls.py

Writes build/soma-menu/controls/frames.json and prints one line per frame on which anything watched changed.
One tracer session, under a minute. Addresses are vanilla Aria.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
import aria_menu_probe as M  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "soma-menu", "controls"))
PB, E = L.ARIA_PLAYER, M.MENU_ENT
WATCH = [(0x02000064, 8), (0x02000065, 8), (0x02025553, 8), (E + 0x0A, 8), (E + 0x0B, 8), (E + 0x13, 8),
         (E + 0x14, 8), (E + 0x15, 8), (E + 0x16, 8), (E + 0x17, 8), (PB + 0x0C, 32), (PB + 0x1E, 16),
         (PB + 0x38, 8), (PB + 0x13A, 8), (M.INFO[5], 32), (M.INFO[0], 32), (M.INFO[0] + 4, 32), (M.DISP + 0x4C, 16)]
NAMES = ["gs64", "gs65", "main", "eA", "eB", "e13", "e14", "e15", "e16", "e17", "equipped", "hp", "potions", "abil_on",
         "se", "bgm", "bgm_status", "bldy"]

SCRIPT = [
    ("open", "START", 2, 40),
    ("main-left", "LEFT", 2, 8), ("main-right", "RIGHT", 2, 8), ("main-L", "L", 2, 8), ("main-R", "R", 2, 8),
    ("main-select", "SELECT", 2, 8), ("main-start", "START", 2, 8),
    ("main-up-wrap", "UP", 2, 8), ("main-down-wrap", "DOWN", 2, 8),
    ("main-hold-down", "DOWN", 70, 6),
    ("main-to-0", "UP", 2, 4), ("main-to-0b", "UP", 2, 4), ("main-to-0c", "UP", 2, 4), ("main-to-0d", "UP", 2, 4),
    ("main-to-0e", "UP", 2, 4), ("main-to-0f", "UP", 2, 4), ("main-to-0g", "UP", 2, 8),
    ("soulset", "A", 2, 40), ("slot-left", "LEFT", 2, 6), ("slot-R", "R", 2, 6), ("slot-start", "START", 2, 6),
    ("red-list", "A", 2, 10), ("red-right", "RIGHT", 2, 6), ("red-left", "LEFT", 2, 6), ("red-up-top", "UP", 2, 6),
    ("red-down", "DOWN", 2, 6), ("red-equip", "A", 2, 12), ("slot-b", "B", 2, 40),
    ("m-down", "DOWN", 2, 6), ("equip", "A", 2, 40), ("hand-list", "A", 2, 10), ("hand-right", "RIGHT", 2, 6),
    ("hand-down", "DOWN", 2, 6), ("hand-equip", "A", 2, 12), ("equip-b", "B", 2, 40),
    ("m-down2", "DOWN", 2, 6), ("item", "A", 2, 40), ("potion", "A", 2, 12), ("potion2", "A", 2, 12),
    ("item-right", "RIGHT", 2, 6), ("item-b", "B", 2, 40),
    ("m-down3", "DOWN", 2, 6), ("ability", "A", 2, 40), ("abil-right", "RIGHT", 2, 6), ("abil-down", "DOWN", 2, 6),
    ("abil-down2", "DOWN", 2, 6), ("abil-A-unowned", "A", 2, 8),
    ("abil-left", "LEFT", 2, 6), ("abil-A", "A", 2, 8), ("abil-b", "B", 2, 40),
    ("close", "B", 2, 30),
]


def main():
    lab = L.Lab("aria-menu-controls", None, variant="lab-spear")
    t = lab.t
    img = open(lab.img, "rb").read()
    tab = M.SONGS + lab.delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    log = []
    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 0))
        M.setup(t)
        t.write(PB + 0x136 + 2, 8, 0x01)        # ability soul 5 not owned (its nibble cleared)
        t.write(PB + 0x1E, 16, 100)             # HP 100 of 320: a Potion can be used
        t.run(20)
        for name, keys, hold, rest in SCRIPT:
            for k, n in ((keys, hold), ("none", rest)):
                t.keys(k)
                got, _ = t.frames(n, WATCH)
                for r in got:
                    row = dict(zip(NAMES, r["v"]))
                    row["se"] = ids.get(row["se"], row["se"])
                    row["bgm"] = ids.get(row["bgm"], row["bgm"])
                    row.update(step=name, keys=k, frame=r["frame"])
                    log.append(row)
            t.keys("none")
    finally:
        lab.close()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "frames.json"), "w") as f:
        json.dump(log, f, indent=0)
    prev = None
    for r in log:
        key = {k: r[k] for k in NAMES}
        if prev is None or key != prev or r["step"] != prev_step:
            print(r["frame"], r["step"], r["keys"], " ".join("%s=%s" % (k, ("%X" % v) if k == "equipped" else v)
                                                             for k, v in key.items()))
        prev, prev_step = key, r["step"]


if __name__ == "__main__":
    main()
