#!/usr/bin/env python3
"""samus-mode spike (m7, the way back): on the mode's image, the castle's start (New as SOMA on an image whose Soma start
is aria:castle-start-00-00, so that Aria's own hero plays the opening as vanilla's does), the opening with A, then
UP beside Mina: which scene object runs (its script index +0x30), Aria's hold, and screenshots. HERO=samus runs the
journey's Samus instead (START after the opening's first conversation).

    python3 tools/spikes/samus-mode/mina_talk.py"""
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

SCENE_UPD = None
opts = dict(C.base_opts("mars"))
opts.update(dict(start_arrival_samus="aria:castle-start-00-00", start_arrival_soma="aria:castle-start-00-00",
                 samus_mode=True))
img, info = C.build_variant("mina-talk", units="all", front_end=True, hero_screen=True, hero_units=True,
                            links="crossings/links-samus-mode.json", **opts)
upd = C.layout.load().to_combined("aria", 0x0805B510)
out = os.path.join(TOOLS, "..", "build", "samus-mode", "mina")
os.makedirs(out, exist_ok=True)
hero = 0 if os.environ.get("HERO") == "samus" else 1
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)


def scenes():
    out = []
    for e in range(0x1B, 0x49):
        a = 0x020004E4 + e * 0x84
        if t.read(a, 32) & ~1 == upd:
            out.append((e, t.read(a + 0x30, 16), t.read(a + 0x40, 32) >> 16))
    return out


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, hero, P, "New")
    t.run(120)
    for i in range(60):                               # the opening, line by line
        p.press("A", 4, 12)
        if i % 10 == 0:
            print("opening", i, "lock", t.read(C.A_LOCK, 8), "scenes", scenes(), "x", W.a_x(t), flush=True)
        if t.read(C.A_LOCK, 8) == 0 and i > 20:
            break
    if hero == 0:
        p.press("START", 4, 20)
    print("after the opening: lock", t.read(C.A_LOCK, 8), "x", W.a_x(t), "scenes", scenes(), flush=True)
    t.shot(os.path.join(out, "1-after-opening.png"))
    t.run(200)
    print("200 frames on: lock", t.read(C.A_LOCK, 8), "x", W.a_x(t), "scenes", scenes(), flush=True)
    t.shot(os.path.join(out, "2-later.png"))
    for target in (120, 140, 100):                    # beside Mina, then UP
        W.castle_to_x(p, target)
        p.press("UP", 4, 30)
        print("UP at x", W.a_x(t), "lock", t.read(C.A_LOCK, 8), "scenes", scenes(), flush=True)
        t.shot(os.path.join(out, "3-up-%d.png" % target))
        print("  regs dispcnt %04X shadow %s" % (t.read(0x03002CB0, 16), " ".join(
            "%04X" % t.read(0x03002C60 + o, 16) for o in range(0, 0x50, 2))), flush=True)
        print("  bg0cnt %04X text pen %d,%d window %d,%d-%d,%d glyph base %08X fg %d bg %d" % (
            t.read(0x04000008, 16), t.read(0x020115A0, 16), t.read(0x020115A2, 16), t.read(0x020115AA, 16),
            t.read(0x020115AC, 16), t.read(0x020115AE, 16), t.read(0x020115B0, 16), t.read(0x02011598, 32),
            t.read(0x020115C4, 16), t.read(0x020115C6, 16)), flush=True)
        for k in range(12):
            p.press("A", 4, 12)
        print("  after A: lock", t.read(C.A_LOCK, 8), "HP", t.read(C.A_HP, 16), flush=True)
    print("problems", P)
finally:
    t.close()
