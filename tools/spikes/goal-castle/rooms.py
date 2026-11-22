#!/usr/bin/env python3
"""goal-castle spike (lane GA): look at castle rooms. HERO=soma|samus, VISITS=SS-RR:x:y[:keys:frames],... each visited
by Aria's room request, then the keys held for that many frames (default none, 60); a screenshot and the hero's place
after each. IMG=path (default: the samus_late check image). Output: build/goal-castle/rooms-<TAG>/."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

E = os.environ.get
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
hero = 1 if E("HERO", "soma") == "soma" else 0
out = os.path.join(TOOLS, "..", "build", "goal-castle", "rooms-" + E("TAG", "x"))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("goal-spike", "mars-demo", "", {})
P = []
t, p = SL.castle(img, out, "r", P, hero)
try:
    for n, v in enumerate(E("VISITS", "05-07:120:120").split(",")):
        parts = v.split(":")
        sec, rm = int(parts[0][:2]), int(parts[0][3:])
        aria_room_request(t, sec, rm, int(parts[1]), int(parts[2]))
        p.run(40)
        keys, frames = (parts[3], int(parts[4])) if len(parts) > 4 else ("none", 60)
        for i in range(frames):
            t.write(0x0201327A, 16, 300 if hero == 1 else 99)
            t.keys(keys)
            p.run(1)
            if i % 30 == 29:
                print(n, v, i + 1, "room", W.a_room(t), "at", W.a_x(t), SL.room_y(t), flush=True)
        t.keys("none")
        t.shot(os.path.join(out, "%02d-%s.png" % (n, parts[0])))
        print(n, v, "room", W.a_room(t), "at", W.a_x(t), SL.room_y(t), "cam", t.read(SL.CAM_X, 16),
              t.read(SL.CAM_Y, 16), flush=True)
finally:
    t.close()
