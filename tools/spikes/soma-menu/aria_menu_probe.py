#!/usr/bin/env python3
"""soma-menu spike (research only): measures Aria's own pause menu for the survey (build/soma-menu/aria-menu-survey.md).
The soma-combat lab's image (tools/spikes/soma-combat/lab.py): New as Soma, a hand-over to a castle room (ARRIVAL,
default 0x8001), an inventory written into Aria's player block (souls of every colour, ability souls, weapons, armour,
accessories, items, gold), then a fixed walk through the menu: START, the main page, SOULSET (slot column, the red
list, DOWN held for the key repeat), EQUIP, ITEM USE, ABILITY, and B out to play.

    python3 tools/spikes/soma-menu/aria_menu_probe.py

Per step (build/soma-menu/probe/<NN-step>/): shot.png, io.bin (0x04000000, 0x60 bytes), disp.bin (Aria's display
shadow gDisplayRegisters 0x03002C60, 0x50 bytes, and its DISPCNT copy 0x03002CB0), pal.bin, oam.bin, vram.bin, ent.bin
(the menu entity 0x02000E2C and the two after it, 0x84 bytes each), plus frames.json: a per-frame record of the menu
state (0x02000064/65), the main cursor (0x02025553), the fade (bldCnt/bldY shadows), the menu entity's list fields and
Aria's music players' song headers mapped to song ids (which sound each key plays). Everything goes under build/
(git-ignored); nothing here writes ROM bytes into the repository. Addresses are vanilla Aria (the lab adds aria_delta
for ROM reads). One tracer session, under a minute.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "build", "soma-menu", "probe"))
PB = L.ARIA_PLAYER
MENU_ENT = 0x02000E2C
INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
SONGS = 0x0827CD38
DISP = 0x03002C60
WATCH = ([(0x02000064, 8), (0x02000065, 8), (0x02025553, 8), (DISP + 0x48, 16), (DISP + 0x4C, 16),
          (0x03002CB0, 16), (MENU_ENT + 0x0B, 8), (MENU_ENT + 0x13, 8), (MENU_ENT + 0x14, 8), (MENU_ENT + 0x15, 8),
          (MENU_ENT + 0x16, 8), (MENU_ENT + 0x17, 8)]
         + [(a, 32) for a in INFO] + [(a + 4, 32) for a in INFO])
NAMES = ["gs64", "gs65", "cursor", "bldcnt", "bldy", "dispcnt", "e0B", "e13", "e14", "e15", "e16", "e17"]


def setup(t):
    w = t.write
    for r in list(range(1, 21)) + [38, 44]:           # red soul bytes (1 = Winged Skeleton); 22 owned, a long list
        w(PB + 0xC0 + r - 1, 8, 1 + (r % 3))
    for b in (1, 2, 3, 4, 6):                         # blue nibbles
        w(PB + 0xF8 + b // 2, 8, t.read(PB + 0xF8 + b // 2, 8) | (1 << (4 * (b & 1))))
    for y in (0, 1, 3, 5):                            # yellow nibbles
        w(PB + 0x112 + y // 2, 8, t.read(PB + 0x112 + y // 2, 8) | (1 << (4 * (y & 1))))
    for a in range(6):                                # ability souls, a nibble each
        w(PB + 0x136 + a // 2, 8, t.read(PB + 0x136 + a // 2, 8) | (1 << (4 * (a & 1))))
    w(PB + 0x13A, 8, 0x05)                            # two of them switched on
    for i, n in ((0, 3), (1, 1), (5, 2), (12, 1)):    # items
        w(PB + 0x38 + i, 8, n)
    for i in (1, 3, 9, 20):                           # weapons
        w(PB + 0x58 + i, 8, 1)
    for i in (2, 4, 0x19, 0x1C):                      # armour 0x93 + i (0x19.. accessories, one list in DSVEdit)
        w(PB + 0x93 + i, 8, 1)
    w(PB + 0x34, 32, 1234)                            # gold
    w(PB + 0x30, 32, 50)                              # experience


def dump(t, name, frames=None):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    t.shot(os.path.join(d, "shot.png"))
    for fn, a, n in (("io.bin", 0x04000000, 0x60), ("disp.bin", DISP, 0x54), ("pal.bin", 0x05000000, 0x400),
                     ("oam.bin", 0x07000000, 0x400), ("vram.bin", 0x06000000, 0x18000), ("ent.bin", MENU_ENT, 0x84 * 3),
                     ("pb.bin", PB, 0x190), ("ewram_lo.bin", 0x02000000, 0x100)):
        with open(os.path.join(d, fn), "wb") as f:
            f.write(t.mem(a, n))


def main():
    lab = L.Lab("aria-menu-probe", None, variant="lab-spear")
    t = lab.t
    img = open(lab.img, "rb").read()
    tab = SONGS + lab.delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    log = []
    n = [0]

    def step(name, keys, frames, hold=2, do_dump=True):
        """Press keys for `hold` frames then release; record every frame; dump at the end."""
        rows = []
        if keys != "none":
            t.keys(keys)
            got, _ = t.frames(hold, WATCH)
            rows += [(keys, r) for r in got]
        t.keys("none")
        got, _ = t.frames(frames, WATCH)
        rows += [("none", r) for r in got]
        for k, r in rows:
            v = r["v"]
            row = dict(zip(NAMES, v[:12]))
            row.update(step=name, keys=k, frame=r["frame"], songs=[ids.get(h, h) for h in v[12:20]],
                       st=[s & 0xFFFF for s in v[20:28]])
            log.append(row)
        if do_dump:
            dump(t, "%02d-%s" % (n[0], name))
        n[0] += 1

    def hold(name, keys, frames):
        rows, _ = t.frames(1, WATCH)
        t.keys(keys)
        got, _ = t.frames(frames, WATCH)
        t.keys("none")
        for r in got:
            v = r["v"]
            row = dict(zip(NAMES, v[:12]))
            row.update(step=name, keys=keys, frame=r["frame"], songs=[ids.get(h, h) for h in v[12:20]],
                       st=[s & 0xFFFF for s in v[20:28]])
            log.append(row)
        got, _ = t.frames(4, WATCH)

    try:
        lab.new_soma()
        lab.aria_goto(int(os.environ.get("ARRIVAL", "0x8001"), 0))
        setup(t)
        t.run(20)
        dump(t, "00-play")
        n[0] = 1
        step("main", "START", 50)
        step("soulset", "A", 50)
        step("soul-down", "DOWN", 12)
        step("soul-up", "UP", 12, do_dump=False)
        step("red-list", "A", 12)
        hold("red-hold-down", "DOWN", 90)
        dump(t, "%02d-red-held" % n[0])
        n[0] += 1
        step("red-R", "R", 8)
        step("red-L", "L", 8)
        step("red-right", "RIGHT", 8)
        step("red-B", "B", 12, do_dump=False)
        step("blue-slot", "DOWN", 10, do_dump=False)
        step("blue-list", "A", 12)
        step("blue-B", "B", 10, do_dump=False)
        step("soul-exit", "B", 50, do_dump=False)
        step("m-down", "DOWN", 8, do_dump=False)
        step("equip", "A", 50)
        step("equip-down", "DOWN", 8)
        step("equip-list", "A", 12)
        step("equip-list-B", "B", 10, do_dump=False)
        step("equip-exit", "B", 50, do_dump=False)
        step("m-down2", "DOWN", 8, do_dump=False)
        step("item", "A", 50)
        step("item-exit", "B", 50, do_dump=False)
        step("m-down3", "DOWN", 8, do_dump=False)
        step("ability", "A", 50)
        step("ability-A", "A", 10)
        step("ability-exit", "B", 50, do_dump=False)
        step("m-up-wrap", "UP", 8, do_dump=False)
        step("close", "B", 40)
    finally:
        lab.close()
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "frames.json"), "w") as f:
        json.dump(log, f, indent=0)
    print("probe in", OUT, len(log), "frames")


if __name__ == "__main__":
    main()
