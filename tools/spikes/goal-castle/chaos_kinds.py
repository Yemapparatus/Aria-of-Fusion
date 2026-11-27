#!/usr/bin/env python3
"""goal-castle spike (lane GA, batch 14; the lead, 2026-11-26: "Chaos mini-orbs were really hard to hit when shooting
with a fully upgraded beam"). Samus in 11-20 (Chaos's first phase) on the samus_late check image: his scene, then
FRAMES frames (her energy kept up; KEYS tapped every 8 frames, HOLD held between, BEAMS=0xNN her beam byte). Every
kind of entity his room makes other than his own, his statues' and their orbs' (by its update): when it first
appears, its slot, enemy id, hit handler, HP (at most), defence, +0x72, how many slot-frames it lived; and, with
KEYS, her hits on each kind (the hit pass's count, by the kind its last hit's slot holds). Output:
build/goal-castle/chaos-kinds-<TAG>/."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import layout as layoutlib  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

E = os.environ.get
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
out = os.path.join(TOOLS, "..", "build", "goal-castle", "chaos-kinds-" + E("TAG", "x"))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("statues-demo", "mars-demo", "", {})
L = layoutlib.load()
OWN = {L.to_combined("aria", a) | 1: n for a, n in ((0x080A2B90, "statue"), (0x080A4184, "orb"),
                                                       (0x080A4340, "chaos"))}
WPN = 0x0203DD00
FRAMES, KEYS, HOLD = int(E("FRAMES", "700")), E("KEYS", ""), E("HOLD", "none")

P, seen, hits = [], collections.OrderedDict(), collections.Counter()
t, p = SL.castle(img, out, "k", P)
try:
    aria_room_request(t, 11, 20, 120, 120)
    p.run(40)
    for i in range(300):
        t.keys("A" if i % 8 < 2 else "none")
        p.run(1)
    t.keys("none")
    if E("BEAMS"):
        t.write(SL.SB_WORDS, 8, int(E("BEAMS"), 0))
    for f in range(FRAMES):
        if f % 40 == 0:
            t.write(0x0201327A, 16, 99)
        if KEYS:
            t.keys(KEYS if f % 8 < 2 else HOLD)
        n = t.read(WPN + 0x1C, 32)
        p.run(1)
        if t.read(WPN + 0x1C, 32) != n:
            s = t.read(0x0203B000 + 0x47, 8) if False else None
            sl = t.read(0x0203B000 + 0x47, 8)
            ku = "%08X" % (t.read(SL.P0 + sl * SL.SLOT, 32) | 1)
            hits[(OWN.get(int(ku, 16), ku), t.read(WPN + 0x30, 16))] += t.read(WPN + 0x1C, 32) - n
        for e in range(0x49, 0xD0):
            a = SL.P0 + e * SL.SLOT
            u = t.read(a, 32)
            if not u:
                continue
            k = "%08X" % (u | 1)
            name = OWN.get(u | 1, "")
            hp = SL.hp(t, a)
            if k not in seen:
                seen[k] = {"name": name, "first": f, "slot": "%02X" % e, "id": t.read(a + 0x36, 8),
                           "hit": "%08X" % t.read(a + 0x80, 32), "hp_max": hp, "def": t.read(a + 0x3D, 8),
                           "x72": t.read(a + 0x72, 8), "slot_frames": 0}
            s = seen[k]
            s["slot_frames"] += 1
            s["hp_max"] = max(s["hp_max"], hp)
            if t.read(a + 0x80, 32) and s["hit"] == "00000000":
                s["hit"] = "%08X" % t.read(a + 0x80, 32)
        if f % 100 == 50:
            t.shot(os.path.join(out, "f%04d.png" % f))
finally:
    t.keys("none")
    t.close()
for k, v in seen.items():
    print(k, json.dumps(v), flush=True)
print("hits (type, defence):", dict(hits))
with open(os.path.join(out, "kinds.json"), "w") as f:
    json.dump({"problems": P, "kinds": seen, "hits": {"%s/t%d" % k: v for k, v in hits.items()}}, f, indent=1)
