#!/usr/bin/env python3
"""samus-mode spike (2026-11-16, the lead: "Sideways moving platforms in Reservoir don't move Samus when she stands on
them"). Samus on the MARS demo image; for each room of SECTOR (ROOMS=a-b), Aria's room request, 40 frames, then
Aria's standable list (0x02013170, count 0x020131B4) read twice 30 frames apart: each listed entity's update (vanilla
Aria), x and y in the room, its +0x48 x speed and +0x4C y speed, and whether it moved."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402,F401
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

E = os.environ.get
sector = int(E("SECTOR", "7"))
r0, r1 = [int(v) for v in E("ROOMS", "0-45").split("-")]
img = E("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "platscan")
os.makedirs(out, exist_ok=True)
L = layout.load()
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=600)
p = AP.Play(t, [])


def listed():
    n = min(t.read(0x020131B4, 8), 16)
    o = {}
    for i in range(n):
        e = t.read(0x02013170 + 4 * i, 32)
        if e and e not in o:
            upd = t.read(e, 32)
            g, v = L.from_combined(upd & ~1) if upd else (None, 0)
            o[e] = ("%s%08X" % ((g or "x")[0], v), AP.AC.sx(t.read(e + 0x42, 16)) + t.read(0x0200A09A, 16),
                    AP.AC.sx(t.read(e + 0x46, 16)) + t.read(0x0200A09E, 16), t.read(e + 0x48, 32), t.read(e + 0x4C, 32))
    return o


def objs():
    """Entities 0x1B-0x7F whose update is one of Aria's special objects (cvaos ObjectNNUpdate: no HP, no enemy id's
    update): slot -> (update, x, y)."""
    o = {}
    for e in range(0x1B, 0x80):
        a = 0x020004E4 + e * 0x84
        upd = t.read(a, 32)
        if not upd or AP.AC.sx(t.read(a + 0x34, 16)) > 0:
            continue
        g, v = L.from_combined(upd & ~1)
        if g == "aria" and 0x08030000 <= v < 0x08070000:
            o[e] = ("a%08X" % v, AP.AC.sx(t.read(a + 0x42, 16)) + t.read(0x0200A09A, 16),
                    AP.AC.sx(t.read(a + 0x46, 16)) + t.read(0x0200A09E, 16))
    return o


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, [], "New")
    W.ride_in(p, [], "r")
    W.step_off_and_board(p, 0, [], "b")
    W.elevator_to_castle(p, [], "c")
    p.run(100)
    for rm in range(r0, r1 + 1):
        aria_room_request(t, sector, rm, 40, 60)
        p.run(40)
        if list(W.a_room(t)) != [sector, rm]:
            print("%02d-%02d not reached (%r)" % (sector, rm, list(W.a_room(t))), flush=True)
            continue
        shp = t.read(0x0201316C, 32)
        if shp:
            g, v = L.from_combined(t.read(shp, 32) & ~1)
            print("%02d-%02d shape slot %02X %s%08X at %d,%d r %d" % (
                sector, rm, (shp - 0x020004E4) // 0x84, (g or "x")[0], v,
                AP.AC.sx(t.read(shp + 0x42, 16)) + t.read(0x0200A09A, 16),
                AP.AC.sx(t.read(shp + 0x46, 16)) + t.read(0x0200A09E, 16), AP.AC.sx(t.read(shp + 0x18, 16))), flush=True)
        a, oa = listed(), objs()
        p.run(30)
        b, ob = listed(), objs()
        for e in sorted(oa):
            if E("FIND") and oa[e][0] in E("FIND").split(","):   # FIND=a08057744,...: those objects, moving or not
                print("%02d-%02d slot %02X object %s at %d,%d" % (sector, rm, e, oa[e][0], oa[e][1], oa[e][2]),
                      flush=True)
            if e in ob and oa[e][1] != ob[e][1] and e not in a:
                print("%02d-%02d slot %02X object %s x %d -> %d y %d (not standable)" % (
                    sector, rm, e, oa[e][0], oa[e][1], ob[e][1], oa[e][2]), flush=True)
        for e in sorted(a):
            x0, x1 = a[e][1], b.get(e, a[e])[1]
            if x0 != x1 or a[e][3] or E("ALLSTAND"):     # ALLSTAND=1: every standable one, moving or not
                print("%02d-%02d slot %02X upd %s x %d -> %d y %d speed x %08X y %08X" % (
                    sector, rm, (e - 0x020004E4) // 0x84, a[e][0], x0, x1, a[e][2], a[e][3], a[e][4]), flush=True)
finally:
    t.close()
