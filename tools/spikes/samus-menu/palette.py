#!/usr/bin/env python3
"""samus-menu spike (research only): which BG palette rows Aria's pause menu uses on each of its pages.

For the lead's fifth report ("a more detailed looking Samus menu picture with more colors"): her portrait is drawn
with three indices of the status page's own palette row, so it can only ever have three tones. If a whole palette row
of the sixteen is referenced by no cell of any page of the menu, the portrait's cells can point at that row and the
unit can write its own colours into it, giving the drawing fifteen of its own.

Measured per page: the enabled backgrounds, and the set of palette rows every visible cell of each refers to. Also
the colours already in each of the sixteen rows while the menu is up. Register values, cell indices and colour
numbers only; nothing is changed and nothing is copied into the repository.

    python3 tools/spikes/samus-menu/palette.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as S  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-menu")
A_MENU = 0x02000064
ENTRIES = [(0, "soulset"), (1, "equip"), (2, "itemuse"), (3, "ability"), (5, "config"), (6, "enemy")]


def page(t, tag):
    """The enabled backgrounds of the page now on screen, and the palette rows their cells ask for."""
    dispcnt = t.read(0x04000000, 16)
    res = {"dispcnt": "0x%04X" % dispcnt, "bgs": {}, "rows": set()}
    for bg in range(4):
        if not (dispcnt & (0x100 << bg)):
            continue
        cnt = t.read(0x04000008 + bg * 2, 16)
        base = 0x06000000 + ((cnt >> 8) & 0x1F) * 0x800
        rows = {}
        for r in range(20):
            for c in range(30):
                v = t.read(base + (r * 32 + c) * 2, 16)
                rows.setdefault(v >> 12, 0)
                rows[v >> 12] += 1
        res["bgs"]["bg%d" % bg] = {"cnt": "0x%04X" % cnt, "map": "0x%08X" % base,
                                   "rows": {str(k): v for k, v in sorted(rows.items())}}
        res["rows"] |= set(rows)
    res["rows"] = sorted(res["rows"])
    return res


def palette(t):
    return ["row %X " % row + " ".join(
        "%04X" % t.read(0x05000000 + row * 32 + i * 2, 16) for i in range(16)) for row in range(16)]


def press(t, keys, hold=4, after=40):
    t.keys(keys)
    t.run(hold)
    t.keys("none")
    t.run(after)


def leave_menu(t):
    for _ in range(4):
        if t.read(A_MENU, 8) != 6:
            return True
        press(t, "B")
    return t.read(A_MENU, 8) != 6


def open_entry(t, idx):
    """From the room: open the menu and pick entry `idx` of the seven."""
    press(t, "START")
    for _ in range(idx):
        press(t, "DOWN", 3, 9)
    press(t, "A", 4, 70)


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    s = S.Sess(S.image("mars"), OUT, "PAL", timeout=58)
    t = s.t
    try:
        S.new_samus_to_castle(s)
        S.goto_room(s, 0, 3, 60, 159)
        res["room"] = page(t, "room")                          # the room behind the menu
        res["room_palette"] = palette(t)
        for row in range(16):                                  # a sentinel in every row's last colour, in the room
            t.write(0x05000000 + row * 32 + 30, 16, 0x1234)
        press(t, "START", 4, 50)
        res["status"] = page(t, "status")
        res["menu_palette"] = palette(t)
        res["rows_menu_reloads"] = [row for row in range(16)
                                    if t.read(0x05000000 + row * 32 + 30, 16) != 0x1234]
        s.shot("PAL-status")
        for row in range(16):                                  # and now a sentinel written while the menu is up
            t.write(0x05000000 + row * 32 + 28, 16, 0x1234)
        leave_menu(t)
        t.run(90)
        res["rows_room_reloads"] = [row for row in range(16)
                                    if t.read(0x05000000 + row * 32 + 28, 16) != 0x1234]
        s.shot("PAL-back-in-room")
        res["problems"] = list(s.P)
    finally:
        s.close()
    for idx, name in ENTRIES:                                  # one session per page: each starts from the room
        s = S.Sess(S.image("mars"), OUT, "P" + name[:3], timeout=58)
        t = s.t
        try:
            S.new_samus_to_castle(s)
            S.goto_room(s, 0, 3, 60, 159)
            open_entry(t, idx)
            res[name] = page(t, name)
            s.shot("PAL-" + name)
        finally:
            s.close()
        res[name]["problems"] = list(s.P)
    used = sorted({r for k, v in res.items() if isinstance(v, dict) and "rows" in v for r in v["rows"]})
    res["rows_used"] = used
    res["rows_free"] = [r for r in range(16) if r not in used]
    S.dump(os.path.join(OUT, "palette.json"), res)
    for line in res["menu_palette"]:
        print(line)
    print("menu reloads rows", res["rows_menu_reloads"])
    print("room reloads rows", res["rows_room_reloads"])
    print("room", res["room"]["dispcnt"], res["room"]["rows"])
    for k in ("status",) + tuple(n for _, n in ENTRIES):
        if k in res:
            print(k, res[k]["dispcnt"], res[k]["rows"], {b: v["rows"] for b, v in res[k]["bgs"].items()})
    print("rows used", used, "free", res["rows_free"], "problems", res.get("problems"))


if __name__ == "__main__":
    main()
