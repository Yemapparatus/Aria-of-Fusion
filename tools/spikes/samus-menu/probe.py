#!/usr/bin/env python3
"""samus-menu spike (research only): what Aria's pause menu shows and offers while each hero plays the castle.

The lead's second play report asks for "No Samus portrait in pause menu", "No functioning suspend feature" and "No
ability to access Samus's pause menu from castle" (piece 5 of their order). This opens the menu in the castle with
START and walks its entries, screenshotting each step, first as Samus and then as Aria's own Soma (the yardstick),
so that what each hero sees can be compared. Nothing is changed.

    python3 tools/spikes/samus-menu/probe.py [steps]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as S  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-menu")
A_MENU = 0x02000064                       # Aria's game mode byte (1 in game)


def walk(s, tag, steps):
    t = s.t
    res = {"mode_in_game": t.read(A_MENU, 8)}
    t.keys("START")
    t.run(4)
    t.keys("none")
    t.run(40)
    res["mode_menu"] = t.read(A_MENU, 8)
    s.shot(tag + "-00-open")
    for k in range(steps):
        t.keys("DOWN")
        t.run(3)
        t.keys("none")
        t.run(9)
        s.shot(tag + "-%02d-down" % (k + 1))
    return res


def sleep_try(s, tag):
    """SLEEP is Aria's own suspend ("Pause the game."): the fifth entry. Pick it and see what the image does."""
    t = s.t
    res = {"mode_in_game": t.read(A_MENU, 8)}
    t.keys("START")
    t.run(4)
    t.keys("none")
    t.run(40)
    for _ in range(4):
        t.keys("DOWN")
        t.run(3)
        t.keys("none")
        t.run(9)
    s.shot(tag + "-sleep-0-cursor")
    f0 = t.read(0x02000000, 32)
    t.keys("A")
    t.run(4)
    t.keys("none")
    t.run(60)
    s.shot(tag + "-sleep-1-after-A")
    res["mode_after_A"] = t.read(A_MENU, 8)
    res["aria_frames_in_60"] = t.read(0x02000000, 32) - f0
    res["dispcnt"] = "0x%04X" % t.read(0x04000000, 16)
    res["bldy"] = t.read(0x04000054, 16)
    t.run(120)
    s.shot(tag + "-sleep-2-held")
    res["mode_held"] = t.read(A_MENU, 8)
    res["aria_frames_total"] = t.read(0x02000000, 32) - f0
    for keys in ("A", "B", "START"):
        t.keys(keys)
        t.run(4)
        t.keys("none")
        t.run(40)
        s.shot(tag + "-sleep-3-" + keys)
        res["mode_after_" + keys] = t.read(A_MENU, 8)
    res["aria_frames_end"] = t.read(0x02000000, 32) - f0
    return res


def main():
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    if steps < 0:                                   # probe.py -1: the SLEEP entry instead of the walk
        for tag, samus in (("SL", True), ("NL", False)):
            s = S.Sess(S.image("mars"), OUT, tag, timeout=58)
            try:
                if samus:
                    S.new_samus_to_castle(s)
                    S.goto_room(s, 0, 3, 60, 159)
                else:
                    S.new_soma(s)
                    s.p.run(90)
                    S.goto_room(s, 0, 3, 60, 159, samus=False)
                r = sleep_try(s, tag)
                print(tag, r)
            finally:
                s.close()
            S.montage(os.path.join(OUT, tag + "-sleep.png"), s.shots, cols=3, scale=2)
        return
    os.makedirs(OUT, exist_ok=True)
    res = {}
    for tag, samus in (("S", True), ("N", False)):
        s = S.Sess(S.image("mars"), OUT, tag, timeout=58)
        try:
            if samus:
                S.new_samus_to_castle(s)
                S.goto_room(s, 0, 3, 60, 159)
            else:
                S.new_soma(s)
                s.p.run(90)
                S.goto_room(s, 0, 3, 60, 159, samus=False)
            res[tag] = walk(s, tag, steps)
            res[tag]["shots"] = [os.path.basename(f) for f in s.shots]
            res[tag]["problems"] = s.P
        finally:
            s.close()
        S.montage(os.path.join(OUT, tag + "-menu.png"), s.shots, cols=4, scale=2)
    S.dump(os.path.join(OUT, "probe.json"), res)
    print(res)


if __name__ == "__main__":
    main()
