#!/usr/bin/env python3
"""goal-castle spike (lane GA): Aria's pause menu with the three Ancient Books held, for the books' text. Soma (or
HERO=samus) in ROOM (default 00-01) on IMG, the books written into Aria's item counts (player block +0x38 + 26..28),
then KEYS (key:frames,... each pressed for 2 frames and then released for the rest) with a screenshot after each.
Output: build/goal-castle/menu-<TAG>/."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

E = os.environ.get
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
hero = 1 if E("HERO", "soma") == "soma" else 0
out = os.path.join(TOOLS, "..", "build", "goal-castle", "menu-" + E("TAG", "x"))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("goal-spike", "mars-demo", "", {})
ARIA_PLAYER = 0x0201325C
t, p = SL.castle(img, out, "m", [], hero)
try:
    room = E("ROOM", "00-01")
    aria_room_request(t, int(room[:2]), int(room[3:]), 120, 100)
    p.run(80)
    for i in (26, 27, 28):
        t.write(ARIA_PLAYER + 0x38 + i, 8, 1)
    for n, step in enumerate(E("KEYS", "START:60,A:40").split(",")):
        k, f = step.split(":")
        t.keys(k)
        p.run(2)
        t.keys("none")
        p.run(int(f))
        t.shot(os.path.join(out, "%02d-%s.png" % (n, k)))
finally:
    t.close()
