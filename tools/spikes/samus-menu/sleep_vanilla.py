#!/usr/bin/env python3
"""samus-menu spike (research only): does Aria's own SLEEP work in plain vanilla Aria of Sorrow, in the room a new
game starts in, and does it work in our image there?

The lead's second play report: "No functioning suspend feature". In the castle both heroes get "It is not possible to
pause at this time." from Aria's SLEEP entry (probe.py). This runs the same keys on plain vanilla Aria (the user's own
ROM, booted through the tracer as the back-dash spike boots it) and on the MARS demo as Soma, each in the room its new
game starts in, and screenshots the result. Nothing is changed.

    python3 tools/spikes/samus-menu/sleep_vanilla.py [vanilla|demo|both]
"""
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import importlib.util
spec = importlib.util.spec_from_file_location("bd_lib", os.path.join(ROOT, "tools", "spikes", "backdash", "bd_lib.py"))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

OUT = os.path.join(ROOT, "build", "samus-menu")
A_MENU, A_FRAME, A_ROOM = 0x02000064, 0x02000000, 0x0200009E


def sleep_here(t, tag, out):
    v = t.read(A_ROOM, 16)
    res = {"room": "%02d-%02d" % (v & 0xFF, v >> 8), "mode": t.read(A_MENU, 8)}
    B.press(t, "START", 4, 40)
    res["mode_menu"] = t.read(A_MENU, 8)
    for _ in range(4):
        B.press(t, "DOWN", 3, 9)
    t.shot(os.path.join(out, tag + "-cursor.png"))
    f0 = t.read(A_FRAME, 32)
    B.press(t, "A", 4, 60)
    t.shot(os.path.join(out, tag + "-after-A.png"))
    res["mode_after_A"] = t.read(A_MENU, 8)
    res["aria_frames"] = t.read(A_FRAME, 32) - f0
    t.run(120)
    t.shot(os.path.join(out, tag + "-held.png"))
    res["dispcnt"] = "0x%04X" % t.read(0x04000000, 16)
    res["aria_frames_total"] = t.read(A_FRAME, 32) - f0
    return res


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    os.makedirs(OUT, exist_ok=True)
    for kind in (("vanilla", "demo") if which == "both" else (which,)):
        t, _ = B.boot(kind, OUT, "sleep-" + kind)
        try:
            print(kind, sleep_here(t, "sleep-" + kind, OUT))
        finally:
            t.close()


if __name__ == "__main__":
    main()
