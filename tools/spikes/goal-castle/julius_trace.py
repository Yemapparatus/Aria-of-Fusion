#!/usr/bin/env python3
"""goal-castle spike (lane GA, batch 14): goal-julius's Samus session with a trace. As tools/emu_checks/goal_castle.py
julius_session (05-07, LEFT into 05-06, his talk, B tapped, his first Julius slot's HP written to 1 at frame 1300),
printing from frame FROM every EVERY frames every slot with his enemy id: HP, hit handler, +0x0A/+0x0B, +0x72,
+0x2D, place; and every hit of hers after FROM: the slot it was on, its type. IMG to reuse an image.
Output: build/goal-castle/julius-trace/."""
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
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
out = os.path.join(TOOLS, "..", "build", "goal-castle", "julius-trace")
os.makedirs(out, exist_ok=True)
if E("DEFINE"):
    G.MUTATIONS["x"] = E("DEFINE")
img = E("IMG") or G.image("x" if E("DEFINE") else None)
FROM, EVERY, WPN = int(E("FROM", "1250")), int(E("EVERY", "50")), 0x0203DD00
P = []
t, p = SL.castle(img, out, "j", P, 0)
try:
    t.write(G.BOSS, 16, t.read(G.BOSS, 16) | 1)
    t.write(G.EVENTS + 4, 32, t.read(G.EVENTS + 4, 32) | (1 << (58 - 32)))
    aria_room_request(t, 5, 7, 40, 120)
    p.run(40)
    G.tap(t, "LEFT", 60, 0, every=1)
    jul, talk = None, False
    for f in range(int(E("FRAMES", "2000"))):
        k = ("A" if f % 8 < 2 else "none") if not talk or f >= 1900 else ("B" if f % 8 < 2 else "none")
        if f >= FROM and f % EVERY == 0 and jul is not None:
            sc = SL.P0 + t.read(jul + 0x17, 8) * SL.SLOT
            print("   scene slot %02X upd %08X s %d/%d/%d; hold +42C %08X; slot0 s %d/%d +10 %08X +4C %08X" % (
                t.read(jul + 0x17, 8), t.read(sc, 32), t.read(sc + 0x0A, 8), t.read(sc + 0x0B, 8),
                t.read(sc + 0x0C, 8), t.read(0x0200042C, 32), t.read(SL.P0 + 0x0A, 8), t.read(SL.P0 + 0x0B, 8),
                t.read(SL.P0 + 0x10, 32), t.read(SL.P0 + 0x4C, 32)), flush=True)
        s = SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.JULIUS)
        if s:
            jul = SL.P0 + s[0] * SL.SLOT
        if jul is not None and t.read(jul + 0x0A, 8) not in (0, 1):
            talk = True
        if jul is not None and f == 1300:
            t.write(jul + 0x34, 16, 1)
            print("f1300: wrote HP 1 to slot %02X" % s[0], flush=True)
        if f % 20 == 0:
            G.keep_hp(t, 0)
        n = t.read(WPN + 0x1C, 32)
        t.keys(k)
        p.run(1)
        if f >= FROM and t.read(WPN + 0x1C, 32) != n:
            sl = t.read(0x0203B000 + 0x47, 8)
            print("  f%d hit slot %02X type %d" % (f, sl, t.read(WPN + 0x30, 16)), flush=True)
        if f >= FROM and f % EVERY == 0:
            rows = []
            for e in s:
                a = SL.P0 + e * SL.SLOT
                rows.append("%02X hp %d hit %08X s %d/%d x72 %02X fl %d at %d,%d" % (
                    e, SL.hp(t, a), t.read(a + 0x80, 32), t.read(a + 0x0A, 8), t.read(a + 0x0B, 8),
                    t.read(a + 0x72, 8), t.read(a + 0x2D, 8), G.sx(t.read(a + 0x42, 16)) if hasattr(G, "sx") else 0,
                    0))
            j17 = t.read(jul + 0x17, 8) if jul else 0
            w = SL.P0 + j17 * SL.SLOT
            print("f%d boss %04X her %r" % (f, t.read(G.BOSS, 16), [W.a_x(t), SL.room_y(t)]), rows,
                  "+14 %02X +0C %d +10 %02X; +17 %02X -> upd %08X +11 %02X id %02X" % (
                      t.read(jul + 0x14, 8), t.read(jul + 0x0C, 8), t.read(jul + 0x10, 8), j17, t.read(w, 32),
                      t.read(w + 0x11, 8), t.read(w + 0x36, 8)) if jul else "", flush=True)
            if t.read(G.BOSS, 16) & 4:
                break
finally:
    t.keys("none")
    t.close()
