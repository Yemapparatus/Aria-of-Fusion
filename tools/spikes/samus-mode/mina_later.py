#!/usr/bin/env python3
"""samus-mode spike (m7, the way back): is Mina still in 00-00 on a later visit? On the mode's image, the castle's
start (New as SAMUS on an image whose Samus start is aria:castle-start-00-00), the opening with A, START; the scene
objects (special object 0x20: its script +0x30, state +0xA) and every live entity's update and screen x; the event
flags 0x20, 0x26 and 0x2E; then out of 00-00 to the right and back in, the same listing, and UP beside Mina.
Writes build/samus-mode/mina-later/.

    python3 tools/spikes/samus-mode/mina_later.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
import sram_trace as T  # noqa: E402

opts = dict(C.base_opts("mars"))
opts.update(dict(start_arrival_samus="aria:castle-start-00-00", start_arrival_soma="aria:castle-start-00-00",
                 samus_mode=True))
img, info = C.build_variant("mina-talk", units="all", front_end=True, hero_screen=True, hero_units=True,
                            links="crossings/links-samus-mode.json", **opts)
L = C.layout.load()
upd20 = L.to_combined("aria", 0x0805B510)
out = os.path.join(TOOLS, "..", "build", "samus-mode", "mina-later")
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)


def flag(n):
    return (t.read(0x0200033C + (n >> 3), 8) >> (n & 7)) & 1


def listing(what):
    print("==", what, "room", W.a_room(t), "x", W.a_x(t), "cam", t.read(0x02000088 + 0, 32) and None,
          "flags 0x20 %d 0x26 %d 0x2E %d" % (flag(0x20), flag(0x26), flag(0x2E)), "lock", t.read(C.A_LOCK, 8),
          flush=True)
    for e in range(0, 0x49):
        a = 0x020004E4 + e * 0x84
        u = t.read(a, 32)
        if not u:
            continue
        row = "  slot %2d upd %08X sx %4d sy %4d" % (e, u, C_sx(t.read(a + 0x42, 16)), C_sx(t.read(a + 0x46, 16)))
        if u & ~1 == upd20:
            row += "  SCENE script %d state 0x%02X" % (t.read(a + 0x30, 16), t.read(a + 0xA, 8))
        print(row, flush=True)


def C_sx(v):
    return v - 0x10000 if v & 0x8000 else v


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, P, "New")
    t.run(120)
    for i in range(60):
        p.press("A", 4, 12)
        if t.read(C.A_LOCK, 8) == 0 and i > 20:
            break
    p.press("START", 4, 20)
    t.run(60)
    listing("after the opening")
    for row in (12, 13, 14, 15):
        cs = [t.read(0x05000000 + row * 32 + 2 * i, 16) for i in range(16)]
        print("BG row %d" % row, " ".join("%d,%d,%d" % (c & 31, (c >> 5) & 31, c >> 10) for c in cs), flush=True)
    for bg, base in ((1, 0x0600E800), (2, 0x0600F000), (3, 0x0600F800), (0, 0x0600E000)):
        rows = {}
        for i in range(0x400):
            e = t.read(base + 2 * i, 16)
            rows[e >> 12] = rows.get(e >> 12, 0) + 1
        print("BG%d map palette rows" % bg, dict(sorted(rows.items())), flush=True)
    t.shot(os.path.join(out, "1-after-opening.png"))
    for k in range(3):
        if W.castle_walk(p, "RIGHT", 900):
            break
    listing("out to the right")
    t.shot(os.path.join(out, "2-out.png"))
    W.castle_walk(p, "LEFT", 600)
    t.run(60)
    listing("back in")
    t.shot(os.path.join(out, "3-back.png"))
    for target in (130, 200, 90):
        W.castle_to_x(p, target)
        p.press("UP", 4, 30)
        print("UP at x", W.a_x(t), "lock", t.read(C.A_LOCK, 8), flush=True)
        t.shot(os.path.join(out, "4-up-%d.png" % target))
        for k in range(12):
            p.press("A", 4, 12)
    print("problems", P)
finally:
    t.close()
