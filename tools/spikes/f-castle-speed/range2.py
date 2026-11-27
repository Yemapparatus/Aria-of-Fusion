#!/usr/bin/env python3
"""f-castle-speed spike: which step of access.py's "play" scenario has Fusion's code inside her update touch
0x03000140-0x0300067F (Fusion's gSpriteData; Aria's sprite list in the castle, not loaded by the swap while the
sprite-test gate is on). The same steps, the tracer's access map dumped after each; output build/f-castle-speed/range2/."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flib as F  # noqa: E402
import access as A  # noqa: E402

s = F.Sess("samus", "range2", timeout=110)
t = s.t


def step(name, fn):
    t.cmd("access 0x03000140 0x03000680 0x%X 0x53414D55" % (F.CTL + 0xBC))
    fn()
    path = os.path.join(s.out, "access-%s.txt" % name)
    t.cmd("access dump %s" % path)
    rows = [ln.split() for ln in open(path)]
    wr = [(r[0], r[2]) for r in rows if int(r[2]) & 0x1F]
    rd = [r[0] for r in rows if int(r[1]) & 0x1F]
    print(name, len(rd), "read,", len(wr), "written", wr[:4], flush=True)


try:
    s.start()
    s.room(0, 3, 300, 159)
    for i in range(3):
        step("walk%d" % i, lambda: (s.keep_hp(), s.window(F.walk_keys, 160)))
    step("missiles", lambda: A.keys(t, [("R", 6), ("R+B", 3), ("R", 20), ("R+B", 3), ("R", 20), ("none", 10)]))
    step("charge", lambda: A.keys(t, [("B", 90), ("none", 30), ("UP+B", 90), ("UP", 4), ("none", 30)]))
    step("ball", lambda: A.keys(t, [("DOWN", 4), ("none", 4), ("DOWN", 4), ("none", 10), ("B", 3), ("none", 30),
                                    ("B", 3), ("none", 40), ("R+B", 3), ("none", 120), ("UP", 4), ("none", 20)]))
    step("jumps", lambda: A.keys(t, [("A", 20), ("none", 4), ("A", 20), ("none", 4), ("A", 30), ("none", 40)]))
    step("room00", lambda: (s.keep_hp(), s.room(0, 0, 100, 150)))
    step("boost", lambda: A.keys(t, [("RIGHT", 150), ("DOWN", 4), ("none", 20), ("A", 2), ("RIGHT+A", 30),
                                     ("none", 60)]))
    step("left", lambda: A.keys(t, [("LEFT", 60), ("LEFT+A", 20), ("LEFT", 20), ("none", 30)]))
    step("room03", lambda: s.room(0, 3, 300, 159))
finally:
    s.close()
