#!/usr/bin/env python3
"""goal-castle spike (lane GA, batch 14; the lead, 2026-11-26: "I was talking about the small blue homing orbs on Chaos
phase 2"). Samus in Chaos's second phase (11-22, reached as samus-chaos-arrival does) on the samus_late check image
(IMG to reuse one), BEAMS her beam byte, KEYS on 2 frames of every EVERY, HOLD between. Every frame, for each small
orb (update cvaos sub_080A537C): its place (room), +0x72, HP, +0x2D (Aria's flash), and its box as the hit pass
builds it (weapons.c enemy_box: Aria's hitbox table 0x03001A58 + 8 x +0x73, +4: x and y offsets, width, height; a
1-wide or 1-high entry is no box); her projectiles (type, place, Fusion's hitbox) and whether one's point lies in an
orb's box. Prints a summary: orb-frames in reach, frames a shot's point was in an orb's box, her hits on orbs, and a
log of the first frames a shot was within 24 px of an orb. Output: build/goal-castle/chaos2-<TAG>/."""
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
out = os.path.join(TOOLS, "..", "build", "goal-castle", "chaos2-" + E("TAG", "x"))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("statues-demo", "mars-demo", "", {})
L = layoutlib.load()
ORB = L.to_combined("aria", 0x080A537C) | 1
WPN, CTL, PROJ = 0x0203DD00, 0x0203B000, 0x02035800 + 0x960
FRAMES, KEYS, HOLD, EVERY = int(E("FRAMES", "900")), E("KEYS", "B"), E("HOLD", "none"), int(E("EVERY", "8"))


def sx(v, bits=16):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def orb_box(t, a, cx, cy):
    ex, ey = sx(t.read(a + 0x42, 16)) + cx, sx(t.read(a + 0x46, 16)) + cy
    b = 0x03001A58 + 8 * t.read(a + 0x73, 8) + 4
    xo, yo, w, h = sx(t.read(b, 8), 8), sx(t.read(b + 1, 8), 8), t.read(b + 2, 8), t.read(b + 3, 8)
    if w == 1 or h == 1:
        return (ex, ey), None
    flip = t.read(a + 0x58, 8)
    if flip & 0x40:
        x1 = ex - xo
        x0 = x1 - w + 1
    else:
        x0 = ex + xo
        x1 = x0 + w - 1
    if flip & 0x80:
        y1 = ey - yo
        y0 = y1 - h + 1
    else:
        y0 = ey + yo
        y1 = y0 + h - 1
    return (ex, ey), (x0, y0, x1, y1)


P, log = [], []
stats = collections.Counter()
t, p = SL.castle(img, out, "o", P)
try:
    aria_room_request(t, 11, 20, 120, 120)
    p.run(40)
    for i in range(300):
        t.keys("A" if i % 8 < 2 else "none")
        p.run(1)
    t.keys("none")
    chaos = SL.P0 + 0x1B * SL.SLOT
    t.write(chaos + 0x0B, 8, 0)
    t.write(chaos + 0x0A, 8, 3)
    for i in range(900):
        if i % 40 == 0:
            t.write(0x0201327A, 16, 99)
        p.run(1)
        if t.read(0x0200009E, 16) == (11 | 22 << 8):
            break
    p.run(120)
    if E("BEAMS"):
        t.write(SL.SB_WORDS, 8, int(E("BEAMS"), 0))
    for f in range(FRAMES):
        if f % 40 == 0:
            t.write(0x0201327A, 16, 99)
        t.keys(KEYS if f % EVERY < 2 else HOLD)
        n = t.read(WPN + 0x1C, 32)
        p.run(1)
        if t.read(WPN + 0x1C, 32) != n:
            sl = t.read(CTL + 0x47, 8)
            if t.read(SL.P0 + sl * SL.SLOT, 32) == ORB:
                stats["orb_hits"] += t.read(WPN + 0x1C, 32) - n
                log.append({"f": f, "hit": "orb", "type": t.read(WPN + 0x30, 16)})
        cx, cy = t.read(SL.CAM_X, 16), t.read(SL.CAM_Y, 16)
        orbs = []
        for e in range(0x1B, 0xD0):
            a = SL.P0 + e * SL.SLOT
            if t.read(a, 32) != ORB:
                continue
            at, box = orb_box(t, a, cx, cy)
            reach = not t.read(a + 0x72, 8) & 4
            orbs.append((e, at, box, reach, SL.hp(t, a), t.read(a + 0x2D, 8)))
            stats["orb_frames"] += 1
            stats["orb_frames_reach"] += reach
            stats["orb_frames_box"] += box is not None
        shots = []
        for k in range(16):
            q = PROJ + k * 0x20
            if t.read(q, 8) & 1:
                shots.append((t.read(q + 0x0F, 8), t.read(q + 0x0A, 16) // 4 - 64, t.read(q + 0x08, 16) // 4))
        stats["shot_frames"] += len(shots)
        for e, at, box, reach, hp, fl in orbs:
            for ty, px, py in shots:
                if box and box[0] <= px <= box[2] and box[1] <= py <= box[3]:
                    stats["point_in_box" + ("" if reach else "_noreach")] += 1
                if abs(px - at[0]) <= 24 and abs(py - at[1]) <= 24 and len(log) < 40:
                    log.append({"f": f, "orb": "%02X" % e, "at": at, "box": box, "reach": reach, "hp": hp,
                                "flash": fl, "shot": (ty, px, py)})
    her = [W.a_x(t), SL.room_y(t)]
finally:
    t.keys("none")
    t.close()
print(json.dumps(dict(stats)), "her", her)
for r in log[:40]:
    print(json.dumps(r))
with open(os.path.join(out, "orbs.json"), "w") as fo:
    json.dump({"problems": P, "stats": stats, "log": log}, fo, indent=1)
