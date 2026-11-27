#!/usr/bin/env python3
"""goal-castle spike (lane GA, batch 14; the lead, 2026-11-26: "MIssiles don't seem to do damage to Graham phase 3").
Samus in 09-04 on the samus_late check image (MARS demo, the demo's whole kit): his scene (A tapped), his first form's
HP written to 1 and her beam until it falls, then windows of WIN frames, beam (B tapped) and missiles (R held, B tapped)
in turn, for FRAMES frames. Each window: every Graham part (enemy 0x6F with a hit handler) by its handler, its HP and
defence (+0x3D) and state (+0x0A) at the window's start and end; the hit pass's hits (weapons.c W32(0x1C) shots that
hit, W16(0x30) the last hit's type, W16(0x3C) its attack, W8(0x3E) the defence it met) and her place. KILL_HANDS=N:
after frame N his hands are put down (state 0xF0, HP 0), as goal-graham does, so his core's phase is reached.
Output: build/goal-castle/graham-missiles[-TAG]/ (screenshots each window)."""
import collections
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
out = os.path.join(TOOLS, "..", "build", "goal-castle", "graham-missiles" + ("-" + E("TAG") if E("TAG") else ""))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("graham-demo", "mars-demo", "", {})
L = layoutlib.load()
NAMES = {L.to_combined("aria", a): n for a, n in ((0x080D4C98, "form1"), (0x080D5E6C, "hand"), (0x080D5E44, "core"))}
WPN = 0x0203DD00
WIN, FRAMES, KILL_HANDS = int(E("WIN", "120")), int(E("FRAMES", "2400")), int(E("KILL_HANDS", "0"))
# kind: (keys held, the fire key added on firing frames, every how many frames it fires)
KINDS = {"beam": ("", "B", 8), "missile": ("R", "B", 12), "beam-up": ("L", "B", 8), "missile-up": ("L+R", "B", 12),
         "beam-jump": ("", "A+B", 24), "missile-jump": ("R", "A+B", 24), "beam-vert": ("UP", "B", 8),
         "missile-vert": ("UP+R", "B", 12)}
ORDER = E("ORDER", "beam-up,missile-up").split(",")
WALK = int(E("WALK", "0"))                          # frames of RIGHT after his first form, before the windows


def box(t, slot):
    """The box the hit pass used for `slot` this frame (weapons.c publishes it for W8(0x88)): x0, y0, x1, y1."""
    t.write(WPN + 0x88, 8, slot)
    return [AP_sx(t.read(WPN + o, 16)) for o in (0x8A, 0x8C, 0x8E, 0x90)]


def parts(t):
    rows = []
    for e in SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.GRAHAM and t.read(a + 0x80, 32)):
        a = SL.P0 + e * SL.SLOT
        h = t.read(a + 0x80, 32) & ~1
        rows.append({"slot": "%02X" % e, "part": NAMES.get(h, "%08X" % h), "hp": SL.hp(t, a),
                     "def": t.read(a + 0x3D, 8), "state": t.read(a + 0x0A, 8), "x72": t.read(a + 0x72, 8),
                     "x": AP_sx(t.read(a + 0x42, 16)) + t.read(SL.CAM_X, 16),
                     "y": AP_sx(t.read(a + 0x46, 16)) + t.read(SL.CAM_Y, 16)})
    return rows


def AP_sx(v):
    return v - 0x10000 if v & 0x8000 else v


P, log = [], []
t, p = SL.castle(img, out, "g", P)
try:
    aria_room_request(t, 9, 4, 40, 120)
    p.run(40)
    t.keys("RIGHT")
    p.run(60)
    SL.tap(t, "A", 700)
    f1_done = False
    for i in range(1500):                           # his first form: HP 1 and her beam
        t.write(0x0201327A, 16, 99)
        ps = parts(t)
        f1 = [r for r in ps if r["part"] == "form1" and r["hp"] > 0]
        if not f1 and any(r["part"] in ("hand", "core") for r in ps):
            f1_done = True
            break
        for r in f1:
            if r["hp"] > 1:
                t.write(SL.P0 + int(r["slot"], 16) * SL.SLOT + 0x34, 16, 1)
        t.keys("B" if i % 8 < 2 else "A" if i % 8 == 4 else "none")
        t.run(1)
    print("form 2 reached:", f1_done, flush=True)
    for i in range(WALK):
        t.write(0x0201327A, 16, 99)
        t.keys("RIGHT")
        t.run(1)
    t.keys("none")
    t.run(10)
    core = [r for r in parts(t) if r["part"] == "core"]
    if core:
        t.write(WPN + 0x88, 8, int(core[0]["slot"], 16))
    kind = ORDER[0]
    for w in range(FRAMES // WIN):
        if KILL_HANDS and w * WIN >= KILL_HANDS:
            for r in parts(t):
                if r["part"] == "hand" and r["state"] != 0xF0:
                    a = SL.P0 + int(r["slot"], 16) * SL.SLOT
                    for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xF0), (0x0B, 8, 0), (0x0C, 8, 0)):
                        t.write(a + o, b, v)
        p0, hits0 = parts(t), t.read(WPN + 0x1C, 32)
        types = collections.Counter()
        for i in range(WIN):
            t.write(0x0201327A, 16, 99)
            t.write(0x0201327C, 16, 99)             # her missiles (Aria's MP word, life.c)
            hold, fire, every = KINDS[kind]
            t.keys((hold + "+" + fire if hold else fire) if i % every < 2 else (hold or "none"))
            n = t.read(WPN + 0x1C, 32)
            t.run(1)
            if E("TRACE_PROJ") and kind == E("TRACE_PROJ") and i < 48:
                pj = []
                for k in range(16):
                    a = 0x02035800 + 0x960 + k * 0x20        # her projectiles (weapons.c SAMUS_BUF + 0x960)
                    if t.read(a, 8) & 1:
                        pj.append((t.read(a + 0x0F, 8), "%02X" % t.read(a, 8), t.read(a + 0x0A, 16) // 4 - 64,
                                   t.read(a + 0x08, 16) // 4, t.read(a + 0x12, 8), [AP_sx(t.read(a + o, 16)) // 4 for o in (0x16, 0x18, 0x1A, 0x1C)]))
                if pj:
                    print("   f%02d" % i, pj, flush=True)
            if t.read(WPN + 0x1C, 32) != n:
                types[(t.read(WPN + 0x30, 16), t.read(WPN + 0x3C, 16), t.read(WPN + 0x3E, 8))] += 1
        p1 = parts(t)
        t.shot(os.path.join(out, "w%02d-%s.png" % (w, kind)))
        row = {"w": w, "kind": kind, "hits": t.read(WPN + 0x1C, 32) - hits0,
               "types": {"%d/a%d/d%d" % k: v for k, v in types.items()},
               "her": [W.a_x(t), SL.room_y(t)], "mars": [t.read(WPN + 0x39, 8), t.read(WPN + 0x3A, 8), t.read(WPN + 0x3B, 8)],
               "core_box": [AP_sx(t.read(WPN + o, 16)) for o in (0x8A, 0x8C, 0x8E, 0x90)],
               "published": t.read(WPN + 0x84, 32), "before": p0, "after": p1}
        log.append(row)
        print(json.dumps({k: row[k] for k in ("w", "kind", "hits", "types", "her", "mars", "core_box", "published")}),
              [(r["part"], r["hp"], r["def"], r["state"], r["x72"], r["x"], r["y"]) for r in p1], flush=True)
        kind = ORDER[(ORDER.index(kind) + 1) % len(ORDER)]
    if E("DUMP"):                                   # every live entity with a hit handler: who stands where
        for e in SL.slots(t, lambda a: t.read(a + 0x3D, 8) == 80 or t.read(a + 0x36, 8) == SL.GRAHAM):
            a = SL.P0 + e * SL.SLOT
            print("  slot %02X id %02X hp %d def %d state %d x72 %02X parent %08X upd %08X hit %08X at %d,%d" % (
                e, t.read(a + 0x36, 8), SL.hp(t, a), t.read(a + 0x3D, 8), t.read(a + 0x0A, 8), t.read(a + 0x72, 8),
                t.read(a + 0x1C, 32), t.read(a, 32), t.read(a + 0x80, 32),
                AP_sx(t.read(a + 0x42, 16)) + t.read(SL.CAM_X, 16), AP_sx(t.read(a + 0x46, 16)) + t.read(SL.CAM_Y, 16)),
                  "box", box(t, e) if t.run(1) is None or True else None, flush=True)
finally:
    t.keys("none")
    t.close()
with open(os.path.join(out, "log.json"), "w") as f:
    json.dump({"problems": P, "log": log}, f, indent=1)
