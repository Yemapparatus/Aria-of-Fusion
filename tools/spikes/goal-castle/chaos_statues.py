#!/usr/bin/env python3
"""goal-castle spike (lane GA, batch 14; the lead, 2026-11-26: "The Chaos phase 1 statues didn't properly take
Samus's abilities like we discussed", "Remove the missile drain effect of the yellow statue", "Chaos mini-orbs were
really hard to hit when shooting with a fully upgraded beam"). Samus (the demo's whole kit, or BEAMS=0xNN for her beam
byte) in 11-20 on the samus_late check image: his scene, then FRAMES frames with KEYS (default none) and her energy
kept up. Every EVERY frames: the entities of his room (slots 0x1B-0xCF with an update): slot, enemy id (+0x36), update,
hit handler (+0x80), HP, defence, +0x0A/+0x0B, +0x22, +0x72, +0x1C (a part's body), place and the hit pass's box for
the statues and orbs; her equipment words, her missiles (Aria's MP word), the lock's bytes (samus.c LATE+4..+9).
DUMP=1 prints every entity once after the scene. Output: build/goal-castle/chaos-<TAG>/."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import layout as layoutlib  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

E = os.environ.get
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
out = os.path.join(TOOLS, "..", "build", "goal-castle", "chaos-" + E("TAG", "x"))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("statues-demo", "mars-demo", "", {})
L = layoutlib.load()
NAMES = {L.to_combined("aria", a) | 1: n for a, n in ((0x080A2B90, "statue"), (0x080A4184, "orb"),
                                                         (0x080A4340, "chaos"))}
WPN = 0x0203DD00
FRAMES, EVERY, KEYS = int(E("FRAMES", "600")), int(E("EVERY", "60")), E("KEYS", "none")


def sx(v):
    return v - 0x10000 if v & 0x8000 else v


def ents(t):
    cx, cy, rows = t.read(SL.CAM_X, 16), t.read(SL.CAM_Y, 16), []
    for e in range(0x1B, 0xD0):
        a = SL.P0 + e * SL.SLOT
        u = t.read(a, 32)
        if not u:
            continue
        rows.append({"slot": "%02X" % e, "name": NAMES.get(u | 1, ""), "id": t.read(a + 0x36, 8), "upd": "%08X" % u,
                     "hit": "%08X" % t.read(a + 0x80, 32), "hp": SL.hp(t, a), "def": t.read(a + 0x3D, 8),
                     "s": [t.read(a + 0x0A, 8), t.read(a + 0x0B, 8)], "i22": t.read(a + 0x22, 8),
                     "x72": t.read(a + 0x72, 8), "body": "%08X" % t.read(a + 0x1C, 32),
                     "at": [sx(t.read(a + 0x42, 16)) + cx, sx(t.read(a + 0x46, 16)) + cy]})
    return rows


P, log = [], []
t, p = SL.castle(img, out, "c", P)
try:
    aria_room_request(t, 11, 20, 120, 120)
    p.run(40)
    for i in range(300):
        t.keys("A" if i % 8 < 2 else "none")
        p.run(1)
    t.keys("none")
    if E("BEAMS"):
        t.write(SL.SB_WORDS, 8, int(E("BEAMS"), 0))
    if E("DUMP"):
        for r in ents(t):
            print(json.dumps(r), flush=True)
    for f in range(FRAMES):
        if f % 40 == 0:
            t.write(0x0201327A, 16, 99)
        if KEYS != "none":
            t.keys(KEYS if f % 8 < 2 else E("HOLD", "none"))
        p.run(1)
        if f % EVERY == EVERY - 1:
            es = ents(t)
            row = {"f": f, "her": [W.a_x(t), SL.room_y(t)], "words": [t.read(SL.SB_WORDS + w, 8) for w in range(3)],
                   "mp": t.read(0x0201327C, 16), "lock": list(t.mem(0x0203D3F4, 6)),
                   "statues": [(r["slot"], r["i22"], r["hp"], r["s"], r["x72"], r["at"]) for r in es
                               if r["name"] == "statue"],
                   "orbs": [(r["slot"], r["hp"], r["def"], r["hit"][-4:], r["s"], r["x72"], r["at"], r["body"][-4:])
                            for r in es if r["name"] == "orb"],
                   "hits": t.read(WPN + 0x1C, 32), "last": [t.read(WPN + 0x30, 16), t.read(WPN + 0x3E, 8)]}
            log.append(row)
            print(json.dumps(row), flush=True)
            t.shot(os.path.join(out, "f%04d.png" % f))
finally:
    t.keys("none")
    t.close()
with open(os.path.join(out, "log.json"), "w") as f:
    json.dump({"problems": P, "log": log}, f, indent=1)
