#!/usr/bin/env python3
"""samus-mode spike (the lead's freezing notes, 2026-11-16): Samus put in ROOM at AT facing FACE (LEFT|RIGHT), her ice
beam (the MARS demo's kit) fired FIRE times, then for 60 frames: the frozen records (EWRAM 0x0203D300, 24 x 6 bytes:
u16 x 2 update, u8 slot, u8 timer) and, for every entity of the ids IDS (hex, comma) or a +0x1C parent among them,
its slot, id, position at the start and the end of the 60 frames and whether it is frozen. IMG= another image."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

E = os.environ.get
room = [int(v) for v in E("ROOM", "07-14").split("-")]
at = [int(v) for v in E("AT", "200,380").split(",")]
face = E("FACE", "RIGHT")
ids = [int(v, 16) for v in E("IDS", "43").split(",")]
img = E("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "freeze-%s" % E("ROOM", "07-14"))
os.makedirs(out, exist_ok=True)
P0, SLOT = 0x020004E4, 0x84
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
p = AP.Play(t, [])


def ents():
    o = {}
    sel = set()
    for e in range(0x1B, 0xD0):
        a = P0 + e * SLOT
        if t.read(a, 32) and t.read(a + 0x36, 8) in ids:
            sel.add(a)
    for e in range(0x1B, 0xD0):
        a = P0 + e * SLOT
        if t.read(a, 32) and (a in sel or t.read(a + 0x1C, 32) in sel):
            o[e] = (t.read(a + 0x36, 8), AP.AC.sx(t.read(a + 0x42, 16)) + t.read(0x0200A09A, 16),
                    AP.AC.sx(t.read(a + 0x46, 16)) + t.read(0x0200A09E, 16))
    return o


def frozen():
    rec = bytes(t.mem(0x0203D300, 24 * 6))
    return sorted(rec[i * 6 + 4] for i in range(24) if rec[i * 6 + 5])


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, [], "New")
    W.ride_in(p, [], "r")
    W.step_off_and_board(p, 0, [], "b")
    W.elevator_to_castle(p, [], "c")
    p.run(100)
    aria_room_request(t, room[0], room[1], at[0], at[1])
    p.run(40)
    t.keys(face)
    p.run(3)
    for k in range(int(E("FIRE", "4"))):
        t.keys(E("FIREKEYS", "B"))
        p.run(2)
        t.keys("none")
        p.run(14)
    a = ents()
    f0 = frozen()
    t.shot(os.path.join(out, "frozen.png"))
    p.run(60)
    b = ents()
    print("room", list(W.a_room(t)), "her", W.a_x(t), "frozen slots", ["%02X" % s for s in f0], "->",
          ["%02X" % s for s in frozen()], "refused", t.read(0x0203DC98, 16), "full", t.read(0x0203DCBE, 8))
    for e in sorted(a):
        print("  slot %02X id %02X at %r -> %r %s" % (e, a[e][0], a[e][1:], b.get(e, (0, None, None))[1:],
                                                     "frozen" if e in f0 else ""))
finally:
    t.close()
