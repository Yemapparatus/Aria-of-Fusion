#!/usr/bin/env python3
"""goal-castle spike (lane GA): the seal's smoke (goal.c 4) beside Aria's own barrier. HERO=soma|samus, MUT=a
goal_castle mutation name (default none). Builds the goal image of tools/emu_checks/goal_castle.py, then visits 05-07
by its left door (Aria's barrier, object 0x06, standing: boss bit 0 clear), 05-05 beside the hole and on it, and 05-07
under its ceiling; a screenshot each, and the effect slots (0x49-0xCF) every 10 frames: their update and their place in room
pixels. Output: build/goal-castle/smoke-<hero>[-MUT]/."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import goal_castle as G  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

E = os.environ.get
hero_name, mut = E("HERO", "soma"), E("MUT", "")
hero = 1 if hero_name == "soma" else 0
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
out = os.path.join(TOOLS, "..", "build", "goal-castle", "smoke-" + hero_name + ("-" + mut if mut else ""))
os.makedirs(out, exist_ok=True)
img = G.image(mut or None)


def fx(t):
    """The effect slots in use: (update, room x, room y)."""
    cx, cy, rows = t.read(SL.CAM_X, 16), t.read(SL.CAM_Y, 16), []
    for i in range(0x49, 0xD0):
        a = SL.P0 + i * SL.SLOT
        u = t.read(a, 32)
        if u:
            x, y = t.read(a + 0x42, 16), t.read(a + 0x46, 16)
            x, y = (x - 0x10000 if x & 0x8000 else x), (y - 0x10000 if y & 0x8000 else y)
            rows.append(("%08X" % u, x + cx, y + cy))
    return rows


P, res = [], {}
t, p = SL.castle(img, out, "s", P, hero)
try:
    for tag, sec, rm, x, y in (("barrier", 5, 7, 60, 150), ("hole", 5, 5, 560, 340), ("on-hole", 5, 5, 640, 340), ("ceiling", 5, 7, 128, 120)):
        aria_room_request(t, sec, rm, x, y)
        p.run(60)
        seen = []
        for i in range(60):
            G.keep_hp(t, hero)
            p.run(1)
            if i % 10 == 9:
                seen.append(fx(t))
        t.shot(os.path.join(out, tag + ".png"))
        kinds = collections.Counter(u for s in seen for u, _, _ in s)
        xs = [x for s in seen for _, x, _ in s]
        ys = [y for s in seen for _, _, y in s]
        res[tag] = {"room": list(W.a_room(t)), "hero": [W.a_x(t), SL.room_y(t)],
                    "cam": [t.read(SL.CAM_X, 16), t.read(SL.CAM_Y, 16)], "per_sample": [len(s) for s in seen],
                    "updates": dict(kinds), "x": [min(xs), max(xs)] if xs else None,
                    "y": [min(ys), max(ys)] if ys else None}
        print(tag, json.dumps(res[tag]), flush=True)
finally:
    t.close()
with open(os.path.join(out, "smoke.json"), "w") as f:
    json.dump({"problems": P, "res": res}, f, indent=1)
print("problems", P)
