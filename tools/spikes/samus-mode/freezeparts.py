#!/usr/bin/env python3
"""samus-mode spike (the lead's freezing notes, 2026-11-16): Samus put in ROOM at AT facing FACE (LEFT|RIGHT), her ice
beam (the MARS demo's kit) fired FIRE times, then for 60 frames: the frozen records (EWRAM 0x0203D300, 24 x 6 bytes:
u16 x 2 update, u8 slot, u8 timer) and, for every entity of the ids IDS (hex, comma) or a +0x1C parent among them,
its slot, id, position at the start and the end of the 60 frames and whether it is frozen. IMG= another image.
MOVE=KEYS:n,... walks her before the 60 frames (the camera follows): a frozen part must keep its room position."""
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
    rec = bytes(t.mem(0x0203D300, 40 * 6))
    return sorted(rec[i * 6 + 4] for i in range(40) if rec[i * 6 + 5])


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
    seq = E("FIRESEQ", "").split(",") if E("FIRESEQ") else [E("FIREKEYS", "B")] * int(E("FIRE", "4"))
    for k in seq:                                      # FIRESEQ=B,B,UP+B,...: one shot each, as the audit fires
        t.keys(k)
        p.run(2)
        t.keys("UP" if "UP" in k else "none")
        p.run(14)
    if E("DUMP"):                                      # DUMP=1F,20: those slots' 0x84 bytes before and after
        for e in [int(v, 16) for v in E("DUMP").split(",")]:
            print("dump %02X" % e, t.mem(P0 + e * SLOT, 0x84).hex())
    if E("NEAR"):                                      # NEAR=px: every entity within px of the first of IDS
        import layout as _L
        Lo = _L.load()
        tgt = next((P0 + e * SLOT for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32)
                    and t.read(P0 + e * SLOT + 0x36, 8) in ids), None)
        if tgt:
            tx = AP.AC.sx(t.read(tgt + 0x42, 16)) + t.read(0x0200A09A, 16)
            ty = AP.AC.sx(t.read(tgt + 0x46, 16)) + t.read(0x0200A09E, 16)
            for e in range(0x1B, 0xD0):
                a = P0 + e * SLOT
                u = t.read(a, 32)
                if not u:
                    continue
                x = AP.AC.sx(t.read(a + 0x42, 16)) + t.read(0x0200A09A, 16)
                y = AP.AC.sx(t.read(a + 0x46, 16)) + t.read(0x0200A09E, 16)
                if abs(x - tx) <= int(E("NEAR")) and abs(y - ty) <= int(E("NEAR")):
                    g, v = Lo.from_combined(u & ~1)
                    par = t.read(a + 0x1C, 32)
                    print("near slot %02X id %02X hp %d upd %s%08X parent %s f72 %X hb %02X @%d,%d" % (
                        e, t.read(a + 0x36, 8), AP.AC.sx(t.read(a + 0x34, 16)), (g or "x")[0], v,
                        "%02X" % ((par - P0) // SLOT) if P0 <= par < P0 + 0xD0 * SLOT else "%08X" % par,
                        t.read(a + 0x72, 8), t.read(a + 0x73, 8), x, y))
    a = ents()
    f0 = frozen()
    t.shot(os.path.join(out, "frozen.png"))
    c0 = (t.read(0x0200A09A, 16), t.read(0x0200A09E, 16))
    if E("WATCH"):                                     # WATCH=1F,20: log the code storing to those slots
        ws = [int(v, 16) for v in E("WATCH").split(",")]
        t.cmd("watch 0x%X 0x%X %s" % (P0 + min(ws) * SLOT, P0 + (max(ws) + 1) * SLOT, os.path.join(out, "watch.txt")))
    for step in [x for x in E("MOVE", "").split(",") if x]:   # MOVE=KEYS:n,...: walk her (the camera follows)
        k, n = step.rsplit(":", 1)
        t.keys(k)
        p.run(int(n))
    t.keys("none")
    p.run(60)
    if E("WATCH"):
        t.cmd("watch off")
    b = ents()
    print("camera", c0, "->", (t.read(0x0200A09A, 16), t.read(0x0200A09E, 16)), "upd", {e: "%08X" % t.read(P0 + e * SLOT, 32) for e in sorted(b)})
    print("room", list(W.a_room(t)), "her", W.a_x(t), "frozen slots", ["%02X" % s for s in f0], "->",
          ["%02X" % s for s in frozen()], "refused", t.read(0x0203DC98, 16), "full", t.read(0x0203DCBE, 8))
    for e in sorted(a):
        print("  slot %02X id %02X at %r -> %r %s" % (e, a[e][0], a[e][1:], b.get(e, (0, None, None))[1:],
                                                     "frozen" if e in f0 else ""))
finally:
    t.close()
