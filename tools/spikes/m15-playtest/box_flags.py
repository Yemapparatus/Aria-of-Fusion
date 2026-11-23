"""Spike (lane PC, 2026-11-22): Aria's box-blocking flags (gEwramData +0x42C, EWRAM 0x0200042C; cvaos sub_0800EF98
refuses a box while any of 0x03000200 is set, and sub_0800CA40 runs the box only while 0x20 is clear) after New as
Soma in seed 1's image, after walking out of 00-00 through its doors, and after a room request.

    python3 tools/spikes/m15-playtest/box_flags.py
Run castle_box.py first (it builds the image). Outputs in build/m15-playtest/box-flags/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks.foreign_items import aria_in_play, to_room  # noqa: E402
from emu_checks.demo_world import a_room  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-playtest", "box-flags")
os.makedirs(OUT, exist_ok=True)
C._STATE["out"] = OUT
IMG = os.path.join(projconfig.BUILD, "m15-playtest", "castle-box", "image")


def flags(t):
    return "0x%08X" % t.read(0x0200042C, 32)


def past_prologue(t, presses=120):
    """The castle's opening scene (Arikado's talk in 00-00) pressed through with A until Aria's flags show no scene
    (bit 0x20 clear, which also lets the box run). Returns the presses it took, or -1."""
    for i in range(presses):
        if not t.read(0x0200042C, 32) & 0x20:
            t.run(30)
            if not t.read(0x0200042C, 32) & 0x20:
                return i
        t.press("A", 4, 16)
    return -1


def main():
    with open(os.path.join(IMG, "combined.json")) as f:
        info = json.load(f)
    s = D.Session(os.path.join(IMG, "combined.gba"), info, OUT, "tmp-flags")
    t = s.t
    rows = []
    try:
        s.p.new(soma=True)
        for i in range(12):
            t.run(10)
            rows.append(("new+%d" % (10 * i + 10), a_room(t), flags(t)))
        t.shot(os.path.join(OUT, "new.png"))
        n = past_prologue(t)
        rows.append(("prologue done after %d presses" % n, a_room(t), flags(t)))
        room0 = a_room(t)
        t.keys("RIGHT")
        for i in range(600):
            t.run(1)
            if a_room(t) != room0:
                break
        t.keys("none")
        for i in range(6):
            t.run(10)
            rows.append(("walked+%d" % (10 * i + 10), a_room(t), flags(t)))
        t.shot(os.path.join(OUT, "walked.png"))
        to_room(t, 0, 5, 215, 300)
        rows.append(("request 00-05", a_room(t), flags(t)))
    finally:
        s.close()
    for r in rows:
        print(*r)
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
